package com.thepit.zeddycompanion;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.os.Bundle;
import android.os.Binder;
import android.os.Process;
import java.security.MessageDigest;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.*;
import org.json.JSONObject;
public class EngineProvider extends ContentProvider {
    @Override public boolean onCreate(){return true;}
    @Override public synchronized Bundle call(String action,String arg,Bundle extras){
        Bundle out=new Bundle();
        try {
            if(extras==null)throw new IOException("Missing request");
            String args=extras.getString("args","{}");
            if(args.length()>524288)throw new IOException("Request too large");
            SharedWorkspace workspace=new SharedWorkspace(getContext());JSONObject a=new JSONObject(args);
            JSONObject shared=null;
            if(action.equals("workspace-status"))shared=workspace.status();
            else if(action.equals("workspace-configure"))shared=workspace.configure(a);
            else if(action.equals("workspace-export"))shared=workspace.export(a);
            if(shared!=null){out.putString("response",new JSONObject().put("ok",true).put("data",shared).toString());return out;}
            File root=getContext().getFilesDir();
            File payload=new File(root,"runtime.zip");
            File sum=new File(root,"runtime.sha256");
            String installedDigest;
            try(InputStream in=getContext().getAssets().open("runtime.sha256")){
                ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] buf=new byte[128];int n;while((n=in.read(buf))!=-1)b.write(buf,0,n);installedDigest=new String(b.toByteArray(),java.nio.charset.StandardCharsets.UTF_8).trim();
            }
            String cachedDigest=sum.isFile()?new String(java.nio.file.Files.readAllBytes(sum.toPath()),java.nio.charset.StandardCharsets.UTF_8).trim():"";
            if(!Python.isStarted())Python.start(new AndroidPlatform(getContext()));
            Python.getInstance().getModule("mobile_backup").callAttr("recover_provider",root.getAbsolutePath());
            cachedDigest=sum.isFile()?new String(java.nio.file.Files.readAllBytes(sum.toPath()),java.nio.charset.StandardCharsets.UTF_8).trim():"";
            if(!payload.exists()||!installedDigest.equals(cachedDigest)){
                if(new File(root,"workspace").exists()){
                    copy("runtime.zip",new File(root,"runtime-next.zip"));copy("runtime.sha256",new File(root,"runtime-next.sha256"));
                    Python.getInstance().getModule("mobile_backup").callAttr("migrate",root.getAbsolutePath());
                }else{copy("runtime.zip",payload);copy("runtime.sha256",sum);}
            }
            if(action.equals("service-check-start")||action.equals("service-check-status")){
                if(Binder.getCallingUid()!=Process.myUid())throw new SecurityException("Run the diagnostic in MyZeddy.");
                JSONObject data;
                if(action.equals("service-check-start")){
                    if(Python.getInstance().getModule("mobile_control").callAttr("busy",root.getAbsolutePath()).toBoolean()||new File(root,"android-launch.json").exists())throw new IOException("Stop the worker and cancel pending launch first.");
                    String nonce=java.util.UUID.randomUUID().toString();
                    Intent i=new Intent(getContext(),TrainerService.class).setAction("com.thepit.zeddybase.SERVICE_CHECK").putExtra("nonce",nonce);
                    getContext().startForegroundService(i);
                    data=new JSONObject().put("nonce",nonce).put("training_started",false);
                }else{
                    File f=new File(root,"android-service-check.json");
                    data=f.isFile()?new JSONObject(new String(java.nio.file.Files.readAllBytes(f.toPath()),java.nio.charset.StandardCharsets.UTF_8)):new JSONObject().put("available",false);
                }
                out.putString("response",new JSONObject().put("ok",true).put("data",data).toString());return out;
            }
            if((action.startsWith("wipe-")||action.equals("appearance-set")||action.equals("owner-authorize")||action.equals("birth-prepare")||action.equals("hatch")||action.equals("hardware-set")||action.equals("limits-set")) && Binder.getCallingUid()!=Process.myUid())throw new SecurityException("Use MyZeddy directly for this owner-only operation.");
            if((action.startsWith("backup-")||action.startsWith("scan-")) && Binder.getCallingUid()!=Process.myUid())throw new SecurityException("Use MyZeddy directly for private backup and restoration.");
            if(action.equals("backup-save-uri")||action.equals("scan-save-uri")){
                File f=new File(root,action.equals("scan-save-uri")?"observatory-export.zip":"backup-export.zip");String hash=a.getString("sha256");
                if(!hash.equals(hash(f)))throw new IOException("Backup changed; create a new backup.");
                Uri uri=Uri.parse(a.getString("uri"));if(!"content".equals(uri.getScheme()))throw new IOException("Select a document using Android.");
                try(InputStream in=new FileInputStream(f);OutputStream outFile=getContext().getContentResolver().openOutputStream(uri,"wt")){
                    if(outFile==null)throw new IOException("Cannot write backup");transfer(in,outFile);outFile.flush();
                }
                try(InputStream in=getContext().getContentResolver().openInputStream(uri)){
                    if(in==null||!hash.equals(hash(in)))throw new IOException("Saved backup could not be verified; keep the private original.");
                }
                out.putString("response",new JSONObject().put("ok",true).put("data",new JSONObject().put("verified",true).put("sha256",hash)).toString());return out;
            }
            if(action.equals("backup-open-uri")){
                Uri uri=Uri.parse(a.getString("uri"));if(!"content".equals(uri.getScheme()))throw new IOException("Select a backup document using Android.");
                File tmp=File.createTempFile("backup-import-", ".tmp",root),dest=new File(root,"backup-import.zip");
                try(InputStream in=getContext().getContentResolver().openInputStream(uri);FileOutputStream f=new FileOutputStream(tmp)){
                    if(in==null)throw new IOException("Cannot read backup");transfer(in,f);f.getFD().sync();
                }
                if(!tmp.renameTo(dest))throw new IOException("Unable to stage backup.");
                action="backup-preview";args="{}";
            }
            String result=Python.getInstance().getModule("portable_bridge").callAttr("request",root.getAbsolutePath(),action,args).toString();
            JSONObject reply=new JSONObject(result);
            if(action.equals("hardware-get")&&reply.optBoolean("ok")){reply.getJSONObject("data").put("readings",new JSONObject(new HardwareProbe(getContext()).snapshot()));result=reply.toString();}
            if(action.equals("wipe-confirm")&&reply.optBoolean("ok")&&reply.getJSONObject("data").optBoolean("authorized")){
                // Android performs the private-data clear and terminates this app. Shared documents are never traversed.
                android.app.ActivityManager am=(android.app.ActivityManager)getContext().getSystemService(Context.ACTIVITY_SERVICE);
                if(am==null||!am.clearApplicationUserData())throw new IOException("Android refused to clear private app data.");
            }
            if(action.equals("engine-execute")&&a.optString("action").equals("start")&&reply.optBoolean("ok")){
                if(!new File(root,"android-launch.json").isFile())throw new IOException("No approved launch request.");
                try{getContext().startForegroundService(new Intent(getContext(),TrainerService.class));}
                catch(Exception failure){Python.getInstance().getModule("mobile_control").callAttr("cancel_pending",root.getAbsolutePath());throw new IOException("Android could not launch foreground trainer. Review and try again.");}
            }
            out.putString("response",result);
        }catch(Exception e){
            try{out.putString("response",new JSONObject().put("ok",false).put("error",e.getMessage()).toString());}catch(Exception ignored){}
        }
        return out;
    }
    private static void transfer(InputStream in,OutputStream out)throws IOException{
        byte[] buf=new byte[65536];int n;long total=0;while((n=in.read(buf))!=-1){total+=n;if(total>2147483648L)throw new IOException("Backup exceeds 2 GiB");out.write(buf,0,n);}
    }
    private static String hash(File f)throws Exception{try(InputStream in=new FileInputStream(f)){return hash(in);}}
    private static String hash(InputStream in)throws Exception{
        MessageDigest md=MessageDigest.getInstance("SHA-256");byte[] buf=new byte[65536];int n;long total=0;while((n=in.read(buf))!=-1){total+=n;if(total>2147483648L)throw new IOException("Backup exceeds 2 GiB");md.update(buf,0,n);}
        StringBuilder b=new StringBuilder();for(byte v:md.digest())b.append(String.format(java.util.Locale.ROOT,"%02x",v&255));return b.toString();
    }
    private void copy(String asset,File dest)throws IOException{
        File tmp=new File(dest.getParentFile(),dest.getName()+".tmp");
        try(InputStream in=getContext().getAssets().open(asset);FileOutputStream out=new FileOutputStream(tmp)){
            byte[] buf=new byte[16384];int n;while((n=in.read(buf))!=-1){out.write(buf,0,n);}out.getFD().sync();
        }
        if(!tmp.renameTo(dest))throw new IOException("Asset initialization failed");
    }
    @Override public Cursor query(Uri u,String[] p,String s,String[] a,String sort){throw new UnsupportedOperationException();}
    @Override public String getType(Uri u){return null;}
    @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
    @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
}
