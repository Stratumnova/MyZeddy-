package com.thepit.zeddycompanion;
import android.app.Instrumentation;
import android.app.Activity;
import android.os.Bundle;
import android.net.Uri;
import org.json.JSONObject;
public class StandaloneSmoke extends Instrumentation {
 @Override public void onCreate(Bundle b){super.onCreate(b);start();}
 JSONObject call(String action)throws Exception{
   Bundle b=new Bundle();b.putString("args","{}");
   Bundle r=getTargetContext().getContentResolver().call(Uri.parse("content://com.thepit.zeddybase.standalone.engine"),action,null,b);
   if(r==null)throw new Exception("No provider response");return new JSONObject(r.getString("response"));
 }
 @Override public void onStart(){Bundle out=new Bundle();try{
   JSONObject status=call("status").getJSONObject("data");if(!status.getBoolean("unborn")||status.getBoolean("training_enabled"))throw new Exception("Expected locked zero state");
   JSONObject self=call("runtime-selfcheck").getJSONObject("data");if(self.getInt("weights")!=0||self.getInt("step")!=0||self.getInt("seed")!=0)throw new Exception("Not zero template");
   if(!call("draft").getBoolean("ok"))throw new Exception("Draft unavailable");
   if(call("engine-execute").optBoolean("ok"))throw new Exception("Training was not locked");
   out.putString("result","PASS actual Android Python, NumPy, zero model and IPC; "+self.toString());finish(Activity.RESULT_OK,out);
 }catch(Exception e){out.putString("result","FAIL "+e.toString());finish(Activity.RESULT_CANCELED,out);}}
}
