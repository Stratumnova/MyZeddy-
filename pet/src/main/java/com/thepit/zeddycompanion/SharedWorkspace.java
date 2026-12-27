package com.thepit.zeddycompanion;
import android.content.*;
import android.database.Cursor;
import android.net.Uri;
import android.provider.DocumentsContract;
import android.os.Binder;
import android.os.Process;
import org.json.JSONObject;
import java.io.*;
import java.nio.charset.StandardCharsets;
final class SharedWorkspace {
    private final Context c;
    SharedWorkspace(Context c){this.c=c;}
    private Uri selected(){String s=c.getSharedPreferences("workspace",0).getString("uri",null);return s==null?null:Uri.parse(s);}
    private boolean allowed(Uri u){if(u==null)return false;for(UriPermission p:c.getContentResolver().getPersistedUriPermissions())if(p.getUri().equals(u)&&p.isReadPermission()&&p.isWritePermission())return true;return false;}
    private Uri child(Uri tree,Uri parent,String name)throws Exception{
        ContentResolver r=c.getContentResolver();String parentId=DocumentsContract.getDocumentId(parent);
        Uri list=DocumentsContract.buildChildDocumentsUriUsingTree(tree,parentId);
        try(Cursor cur=r.query(list,new String[]{DocumentsContract.Document.COLUMN_DOCUMENT_ID,DocumentsContract.Document.COLUMN_DISPLAY_NAME,DocumentsContract.Document.COLUMN_MIME_TYPE},null,null,null)){
            if(cur==null)throw new IOException("Folder is unavailable");
            while(cur.moveToNext())if(name.equals(cur.getString(1))){
                if(!DocumentsContract.Document.MIME_TYPE_DIR.equals(cur.getString(2)))throw new IOException("Expected folder: "+name);
                return DocumentsContract.buildDocumentUriUsingTree(tree,cur.getString(0));
            }
        }
        Uri result=DocumentsContract.createDocument(r,parent,DocumentsContract.Document.MIME_TYPE_DIR,name);
        if(result==null)throw new IOException("Unable to create "+name);return result;
    }
    private Uri root(Uri tree)throws Exception{
        Uri r=DocumentsContract.buildDocumentUriUsingTree(tree,DocumentsContract.getTreeDocumentId(tree));
        // The folder selected by the user is the workspace; no silent traversal to parents.
        return r;
    }
    JSONObject status()throws Exception{return new JSONObject().put("configured",allowed(selected()));}
    JSONObject configure(JSONObject a)throws Exception{
        if(Binder.getCallingUid()!=Process.myUid())throw new SecurityException("Only MyZeddy can grant a workspace");
        Uri tree=Uri.parse(a.getString("uri"));
        if(!allowed(tree)||!DocumentsContract.isTreeUri(tree))throw new SecurityException("Persistent folder permission required");
        Uri parent=root(tree);
        for(String n:new String[]{"Materials","Imports","Exports","Backups","Documentation"})child(tree,parent,n);
        Uri reports=child(tree,parent,"Reports");for(String n:new String[]{"Before-Training","During-Training","After-Training"})child(tree,reports,n);
        if(!c.getSharedPreferences("workspace",0).edit().putString("uri",tree.toString()).commit())throw new IOException("Could not persist folder selection");
        return status();
    }
    JSONObject export(JSONObject a)throws Exception{
        Uri tree=selected();if(!allowed(tree))throw new IOException("Select a shared folder in MyZeddy first");
        String name=a.getString("filename"),md=a.getString("markdown");
        if(!name.matches("[A-Za-z0-9._-]{1,100}\\.md")||md.getBytes(StandardCharsets.UTF_8).length>524288)throw new IOException("Invalid Markdown export");
        Uri dir=child(tree,root(tree),"Exports");
        if(name.startsWith("Zeddybase-pre-")||name.startsWith("Zeddybase-during-")||name.startsWith("Zeddybase-post-")){
            Uri reports=child(tree,root(tree),"Reports");
            dir=child(tree,reports,name.startsWith("Zeddybase-pre-")?"Before-Training":name.startsWith("Zeddybase-during-")?"During-Training":"After-Training");
        }
        // createDocument creates a new document; never opens the existing filename for overwrite.
        Uri out=DocumentsContract.createDocument(c.getContentResolver(),dir,"text/markdown",name);
        if(out==null)throw new IOException("Could not create export");
        try(OutputStream f=c.getContentResolver().openOutputStream(out,"wt")){if(f==null)throw new IOException("Could not open export");f.write(md.getBytes(StandardCharsets.UTF_8));f.flush();}
        return new JSONObject().put("saved",true).put("filename",name);
    }
}
