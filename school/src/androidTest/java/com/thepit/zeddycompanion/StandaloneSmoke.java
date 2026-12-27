package com.thepit.zeddycompanion;
import android.app.Instrumentation;
import android.content.Context;
import android.content.Intent;
import android.content.ContentValues;
import android.provider.MediaStore;
import android.os.Bundle;
import android.net.Uri;
import org.json.JSONObject;
public class StandaloneSmoke extends Instrumentation {
    private boolean releasedCheck=false,startApproved=false,restoreStaged=false,pitQa=false,fixtureWipe=false,stageBirth=false;
    public void onCreate(Bundle args){super.onCreate(args);releasedCheck=args!=null && "true".equals(args.getString("releasedCheck"));startApproved=args!=null && "true".equals(args.getString("startApproved"));restoreStaged=args!=null && "true".equals(args.getString("restoreStaged"));pitQa=args!=null && "true".equals(args.getString("pitQa"));stageBirth=args!=null && "true".equals(args.getString("stageBirth"));fixtureWipe=args!=null && "true".equals(args.getString("fixtureWipe"));start();}
    JSONObject request(String action, JSONObject args) throws Exception {
        Bundle b=new Bundle();b.putString("args",args.toString());
        Bundle result=getTargetContext().getContentResolver().call(Uri.parse("content://com.thepit.zeddybase.standalone.engine"),action,null,b);
        if(result==null)throw new Exception("No provider response");
        return new JSONObject(result.getString("response"));
    }
    JSONObject ok(String action) throws Exception {
        JSONObject r=request(action,new JSONObject());
        if(!r.optBoolean("ok"))throw new Exception(action+" refused: "+r.optString("error"));
        return r.getJSONObject("data");
    }
    String okReport() throws Exception {JSONObject r=request("run-report",new JSONObject().put("phase","pre"));if(!r.optBoolean("ok"))throw new Exception("Report failed");return r.getJSONObject("data").getString("markdown");}
    public void onStart(){
        Bundle r=new Bundle();
        try{
            if(releasedCheck){
                JSONObject s=ok("status"),e=ok("runtime-selfcheck");
                if(!s.optBoolean("hatched")||!s.optBoolean("released")||s.optInt("lessons")!=100||s.optInt("stop_at")!=100||s.optBoolean("running"))throw new Exception("Expected held released first set");
                if(!"2.2.4".equals(e.optString("numpy"))||e.optInt("weights",-1)!=0)throw new Exception("Runtime selfcheck failed");
                JSONObject hw=ok("hardware-get");
                for(String k:new String[]{"thermal_enabled","battery_enabled","battery_temp_enabled","ram_enabled","storage_enabled","cpu_enabled","auto_resume"})if(hw.getJSONObject("settings").getBoolean(k))throw new Exception("Unexpected enabled hardware guard");
                Intent ui=new Intent(getTargetContext(),MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                MainActivity a=(MainActivity)startActivitySync(ui);waitForIdleSync();
                if(getTargetContext().getPackageName().endsWith(".pet")){
                    JSONObject result=ok("service-check-start");String nonce=result.getString("nonce");boolean passed=false;
                    for(int i=0;i<80;i++){Thread.sleep(250);JSONObject c=ok("service-check-status");if(nonce.equals(c.optString("nonce"))){if(!c.optBoolean("ok")||c.optBoolean("training_started"))throw new Exception("Diagnostic failed "+c);JSONObject q=c.getJSONObject("publication");for(String k:new String[]{"governance","joint","approval","presleep","no_overwrite"})if(!q.getBoolean(k))throw new Exception("Publication failed "+k);passed=true;break;}}
                    if(!passed)throw new Exception("Diagnostic timeout");
                    if(startApproved){Thread.sleep(2000);
                        JSONObject au=request("owner-authorize",new JSONObject().put("confirm",true));if(!au.optBoolean("ok"))throw new Exception("Owner authorization refused");
                        JSONObject args=new JSONObject().put("action","start").put("arguments",new JSONObject());
                        JSONObject pr=request("engine-preview",args);if(!pr.optBoolean("ok")||!pr.getJSONObject("data").optBoolean("authorized"))throw new Exception("Start preview refused "+pr);
                        JSONObject initialLast=ok("status").optJSONObject("last_launch_result");String oldNonce=initialLast==null?"":initialLast.optString("nonce");
                        JSONObject go=request("engine-execute",args.put("approval",pr.getJSONObject("data").getString("approval")));if(!go.optBoolean("ok"))throw new Exception("Start refused "+go);
                        // Leave the foreground app active until a terminal checkpoint or actual error.
                        for(int i=0;i<3600;i++){Thread.sleep(1000);JSONObject st=ok("status");JSONObject last=st.optJSONObject("last_launch_result");if(st.optInt("saved",-1)==100&&!st.optBoolean("running")){r.putString("stream","PASS: owner-approved first 100 complete");finish(-1,r);return;}if(i>8&&last!=null&&!oldNonce.equals(last.optString("nonce"))&&"refused_or_stopped".equals(last.optString("status"))&&!st.optBoolean("running"))throw new Exception("Run stopped: "+last.optString("reason"));}
                        throw new Exception("Run verification timed out");
                    }
                }else if(startApproved)throw new Exception("Workshop cannot start owner verification");
                r.putString("stream","PASS: released state preserved; no-training runtime and publication checks");finish(-1,r);return;
            }
            if(restoreStaged && getTargetContext().getPackageName().endsWith(".pet")){
                JSONObject preview=ok("backup-preview");
                JSONObject restored=request("backup-restore",new JSONObject().put("approval",preview.getString("approval")).put("confirm",true));
                if(!restored.optBoolean("ok"))throw new Exception("Staged backup restoration failed: "+restored.optString("error"));
            }
            JSONObject s=ok("status"),e=ok("runtime-selfcheck");if(ok("exam-library").optJSONArray("exams")==null)throw new Exception("Exam library unavailable");if(s.optBoolean("hatched"))throw new Exception("Existing hatch changed unexpectedly");
            if(!s.optBoolean("unborn")||s.optBoolean("training_enabled")||s.optBoolean("released"))throw new Exception("Existing nonempty or released workspace; refused");
            if(!"2.2.4".equals(e.optString("numpy"))||e.optInt("weights",-1)!=0||e.optInt("step",-1)!=0||e.optInt("seed",-1)!=0)throw new Exception("Invalid runtime selfcheck");
            if(ok("rollback-list").getJSONArray("saves").length()!=0)throw new Exception("Unexpected saves");
            JSONObject hw=ok("hardware-get"),hc=hw.getJSONObject("settings"),readings=hw.getJSONObject("readings");
            for(String k:new String[]{"thermal_enabled","battery_enabled","battery_temp_enabled","ram_enabled","storage_enabled","cpu_enabled","auto_resume"})if(hc.getBoolean(k))throw new Exception("Fresh hardware default enabled: "+k);
            for(String k:new String[]{"thermal_level","battery_pct","battery_c","ram_mib","storage_mib","available_processors"})if(readings.isNull(k))throw new Exception("Expected Android 14 reading unavailable: "+k);
            JSONObject hargs=new JSONObject().put("settings",hc).put("revision",hw.getString("revision")).put("confirm",false);
            if(request("hardware-set",hargs).optBoolean("ok"))throw new Exception("Unconfirmed hardware edit accepted");
            if(getTargetContext().getPackageName().endsWith(".pet")){
                hargs.put("confirm",true);if(!request("hardware-set",hargs).optBoolean("ok"))throw new Exception("Confirmed disabled hardware settings save failed");
            }else if(request("hardware-set",hargs.put("confirm",true)).optBoolean("ok"))throw new Exception("Workshop wrote hardware settings");
            if(!s.optBoolean("manual_controls_available")||request("owner-authorize",new JSONObject().put("confirm",false)).optBoolean("ok"))throw new Exception("Manual controls or explicit confirmation check failed");
            if(request("engine-execute",new JSONObject().put("action","start").put("arguments",new JSONObject()).put("approval","bad")).optBoolean("ok"))throw new Exception("Launch incorrectly accepted");
            // Actual activity navigation; no model state changes.
            Intent ui=new Intent(getTargetContext(),MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            MainActivity activity=(MainActivity)startActivitySync(ui);waitForIdleSync();
            runOnMainSync(()->{activity.navigate(1,0);activity.onBackPressed();if(activity.tab!=0)throw new AssertionError("Back navigation failed");activity.openHelp();if(!activity.helpOpen||!activity.body.getChildAt(0).toString().contains("TextView"))throw new AssertionError("Zeddy101 page unavailable");activity.onBackPressed();if(activity.helpOpen||activity.tab!=0)throw new AssertionError("Help back navigation failed");activity.examOpen=true;activity.render();if(!activity.examOpen)throw new AssertionError("Exam screen unavailable");activity.onBackPressed();if(activity.examOpen)throw new AssertionError("Exam back navigation failed");activity.navigate(activity.school?4:3,0);if(activity.status.optJSONObject("settings_review")==null)throw new AssertionError("Settings journal unavailable");activity.onBackPressed();});
            runOnMainSync(()->{android.graphics.Bitmap art=activity.emojiBitmap("🐣","💚");if(art.getWidth()!=512||art.getHeight()!=512)throw new AssertionError("Emoji kitchen bitmap dimensions");boolean seen=false;for(int y=0;y<512;y+=8)for(int x=0;x<512;x+=8)if(android.graphics.Color.alpha(art.getPixel(x,y))!=0)seen=true;if(!seen)throw new AssertionError("Emoji kitchen blank art");art.recycle();});
            if(getTargetContext().getPackageName().endsWith(".pet")){
                JSONObject scan=ok("scan-create");if(scan.optInt("snapshots")!=1)throw new Exception("Unborn scan incorrect");
                ContentValues sv=new ContentValues();sv.put(MediaStore.Downloads.DISPLAY_NAME,"Zeddy-scan-qa-"+System.currentTimeMillis()+".zip");sv.put(MediaStore.Downloads.MIME_TYPE,"application/zip");Uri scanUri=getTargetContext().getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,sv);
                if(scanUri==null)throw new Exception("Cannot create scan test file");
                try {
                    JSONObject sr=request("scan-save-uri",new JSONObject().put("uri",scanUri.toString()).put("sha256",scan.getString("sha256")));
                    if(!sr.optBoolean("ok")||!sr.getJSONObject("data").optBoolean("verified"))throw new Exception("Scan export failed");
                    try(java.util.zip.ZipInputStream zi=new java.util.zip.ZipInputStream(getTargetContext().getContentResolver().openInputStream(scanUri))){
                        java.util.zip.ZipEntry member=zi.getNextEntry();if(member==null||!"scan.json".equals(member.getName()))throw new Exception("Scan member mismatch");
                        java.io.ByteArrayOutputStream raw=new java.io.ByteArrayOutputStream();byte[] bb=new byte[4096];int nn;while((nn=zi.read(bb))!=-1)raw.write(bb,0,nn);
                        JSONObject xx=new JSONObject(raw.toString("UTF-8"));if(!"myzeddy-observatory-v1".equals(xx.optString("schema"))||xx.getJSONArray("snapshots").getJSONObject(0).optInt("weights")!=0||zi.getNextEntry()!=null)throw new Exception("Scan format mismatch");
                    }
                }finally{getTargetContext().getContentResolver().delete(scanUri,null,null);}
                JSONObject appearance=ok("appearance-get");
                if(!appearance.has("egg")||!appearance.has("workshop_settings"))throw new Exception("Missing appearance fields");
                JSONObject badAppearance=new JSONObject(appearance.toString()).put("egg","not an emoji");
                if(request("appearance-set",badAppearance).optBoolean("ok"))throw new Exception("Invalid appearance accepted");
                boolean oldDev=ok("draft").optBoolean("developer");
                if(!oldDev&&!fixtureWipe){
                    if(request("wipe-preview",new JSONObject()).optBoolean("ok"))throw new Exception("Wipe preview accepted without Developer Options");
                }else try{
                    if(fixtureWipe)request("developer",new JSONObject().put("enabled",true));
                    JSONObject wipe=ok("wipe-preview");
                    if(request("wipe-confirm",new JSONObject().put("approval",wipe.getString("approval")).put("confirm",true).put("phrase","WRONG")).optBoolean("ok"))throw new Exception("Wrong wipe phrase accepted");
                    if(!ok("status").optBoolean("unborn"))throw new Exception("Wipe refusal changed state");
                    if(fixtureWipe){
                        if(!getTargetContext().getPackageName().equals("com.thepit.zeddybase.fixture.pet"))throw new Exception("Wipe fixture cannot run on owner application");
                        request("appearance-set",new JSONObject(appearance.toString()).put("egg","🐉"));
                        try(java.io.FileOutputStream f=new java.io.FileOutputStream(new java.io.File(getTargetContext().getFilesDir(),"wipe-fixture-sentinel"))){f.write(1);}
                        JSONObject fresh=ok("wipe-preview");
                        request("wipe-confirm",new JSONObject().put("approval",fresh.getString("approval")).put("confirm",true).put("phrase","WIPE MYZEDDY"));
                        throw new Exception("Expected fixture app process to be terminated by Android");
                    }
                }finally{if(fixtureWipe&&!oldDev)request("developer",new JSONObject().put("enabled",false));}
                if(pitQa){
                    JSONObject session=ok("assistant-start");
                    java.io.File tokenFile=new java.io.File(getTargetContext().getFilesDir(),"pit-qa-session.json");
                    try{
                        try(java.io.FileOutputStream f=new java.io.FileOutputStream(tokenFile)){f.write(session.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8));f.getFD().sync();}
                        boolean seen=false;
                        for(int i=0;i<200;i++){Thread.sleep(250);JSONObject proposal=ok("assistant-proposal").optJSONObject("proposal");if(proposal!=null&&"sequence-hold".equals(proposal.optString("action"))){seen=true;break;}}
                        if(!seen)throw new Exception("PIT proposal not received by app");
                        ok("assistant-clear");
                    }finally{tokenFile.delete();ok("assistant-stop");}
                }
                JSONObject backup=ok("backup-create");
                ContentValues cv=new ContentValues();cv.put(MediaStore.Downloads.DISPLAY_NAME,"MyZeddy-instrumentation-"+System.currentTimeMillis()+".zip");cv.put(MediaStore.Downloads.MIME_TYPE,"application/zip");
                Uri dest=getTargetContext().getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,cv);
                if(dest==null)throw new Exception("Could not create test document");
                try{
                    JSONObject saved=request("backup-save-uri",new JSONObject().put("uri",dest.toString()).put("sha256",backup.getString("sha256")));
                    if(!saved.optBoolean("ok")||!saved.getJSONObject("data").optBoolean("verified"))throw new Exception("Actual backup export failed: "+saved.optString("error"));
                    JSONObject review=request("backup-open-uri",new JSONObject().put("uri",dest.toString()));
                    if(!review.optBoolean("ok"))throw new Exception("Actual backup import failed: "+review.optString("error"));
                    // Restore exact same unborn state, with old state preserved in private archive.
                    JSONObject restore=request("backup-restore",new JSONObject().put("approval",review.getJSONObject("data").getString("approval")).put("confirm",true));
                    if(!restore.optBoolean("ok")||!ok("status").optBoolean("unborn"))throw new Exception("Actual backup restoration failed: "+restore.optString("error"));
                }finally{getTargetContext().getContentResolver().delete(dest,null,null);}
                if(pitQa){
                    runOnMainSync(()->activity.saveBackup(backup));
                    boolean picker=false;
                    android.app.UiAutomation automation=getUiAutomation();
                    for(int i=0;i<30;i++){Thread.sleep(200);android.view.accessibility.AccessibilityNodeInfo node=automation.getRootInActiveWindow();if(node!=null){String pkg=String.valueOf(node.getPackageName());if(pkg.contains("documentsui")){picker=true;break;}}}
                    if(!picker)throw new Exception("Android document picker not observed");
                    automation.performGlobalAction(android.accessibilityservice.AccessibilityService.GLOBAL_ACTION_BACK);Thread.sleep(500);
                }
                JSONObject start=ok("service-check-start");String nonce=start.getString("nonce");boolean passed=false;
                for(int i=0;i<40;i++){Thread.sleep(250);JSONObject check=ok("service-check-status");if(nonce.equals(check.optString("nonce"))){if(!check.optBoolean("ok")||check.optBoolean("training_started"))throw new Exception("Service check failed: "+check);passed=true;break;}}
                if(!passed)throw new Exception("No foreground service diagnostic result");
                if(stageBirth){
                    JSONObject b=ok("birth-prepare"),v=ok("release-preview"),st=ok("status");
                    if(!b.optBoolean("ready")||b.optInt("lessons")!=100||v.optBoolean("authorized")||v.getJSONArray("rows").length()!=100||st.optBoolean("released")||st.optBoolean("training_enabled")||!st.optBoolean("unborn"))throw new Exception("First-set staging failed");
                    if(!okReport().contains("first_set_ready"))throw new Exception("Report handoff missing");
                    r.putString("birth_digest",b.getString("sha256"));
                }
            }
            runOnMainSync(activity::finish);
            r.putString("stream","PASS: "+getTargetContext().getPackageName()+" actual same-signature IPC, private seed 0 runtime, NumPy 2.2.4, no checkpoint writes or training launch; navigation verified\n");
            finish(-1,r);
        }catch(Exception x){r.putString("stream","FAIL: "+x.getMessage()+"\n");finish(0,r);}
    }
}
