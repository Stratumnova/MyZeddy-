package com.thepit.zeddycompanion;
import android.app.Activity;
import android.app.AlertDialog;
import android.content.Intent;
import android.content.ComponentName;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.os.Bundle;
import android.net.Uri;
import android.view.Gravity;
import android.view.View;
import android.widget.*;
import android.util.Base64;
import org.json.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

public class MainActivity extends Activity {
    static final int BG=0xff100e13, PANEL=0xff211c26, PANEL2=0xff2d2634, TEXT=0xfff7eee3, MUTED=0xffc1b6c4, ACCENT=0xffffbb70, GREEN=0xff9de3b2, ERROR=0xffff9797;
    static final String PET="com.thepit.zeddybase.pet", SCHOOL="com.thepit.zeddybase.school", CLASS="com.thepit.zeddycompanion.MainActivity";
    static final String BRIDGE="/system/bin/chroot /data/local/pit/rootfs /usr/bin/python3 -I /var/local/pit/lab/zeddybase-apps/bridge/companion.py ";
    final ExecutorService io=Executors.newSingleThreadExecutor();
    LinearLayout root, body, nav; TextView notice; ScrollView scroll;
    JSONObject status=new JSONObject(),draft=new JSONObject(); boolean school, online=false,busy=false; int tab=0,packet=0;
    String fail="";
    static final int PICK_MD=40,SAVE_MD=41; boolean documentPending=false; String pendingMd="";
    interface Result {void run(JSONObject data);}
    int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    @Override public void onCreate(Bundle b){super.onCreate(b);school=getPackageName().equals(SCHOOL);
        getWindow().setStatusBarColor(BG);getWindow().setNavigationBarColor(BG);refresh();}
    @Override protected void onResume(){super.onResume(); if(root!=null&&!busy&&!documentPending)refresh();}
    @Override protected void onDestroy(){io.shutdownNow();super.onDestroy();}
    JSONObject obj(String k,Object v){JSONObject o=new JSONObject();try{o.put(k,v);}catch(Exception ignored){}return o;}
    JSONObject call(String action,JSONObject args) throws Exception {
        Process p=Runtime.getRuntime().exec(new String[]{"su","-c",BRIDGE+action+" --stdin"});
        try(OutputStream out=p.getOutputStream()){out.write(args.toString().getBytes(StandardCharsets.UTF_8));out.flush();}
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        try(InputStream in=p.getInputStream()){byte[] b=new byte[4096];int n;while((n=in.read(b))!=-1)bytes.write(b,0,n);}
        int code=p.waitFor();
        String raw=new String(bytes.toByteArray(),StandardCharsets.UTF_8).trim();
        if(raw.length()==0)throw new IOException("PIT bridge unavailable (exit "+code+"). Check root permission and local engine.");
        JSONObject r=new JSONObject(raw.substring(raw.lastIndexOf('\n')+1));
        if(!r.optBoolean("ok"))throw new IOException(r.optString("error","Request refused"));
        return r.getJSONObject("data");
    }
    void refresh(){if(busy)return;busy=true;render();io.execute(()->{
        try{JSONObject s=call("status",new JSONObject());JSONObject d=call("draft",new JSONObject());runOnUiThread(()->{status=s;draft=d;online=true;busy=false;fail="";render();});}
        catch(Exception e){runOnUiThread(()->{online=false;busy=false;fail=e.getMessage();render();});}
    });}
    void act(String a,JSONObject args,Result cb){if(busy||!online)return;busy=true;if(notice!=null)notice.setText("Checking…");
        io.execute(()->{try{JSONObject d=call(a,args);runOnUiThread(()->{busy=false;cb.run(d);});}
            catch(Exception e){runOnUiThread(()->{busy=false;toast(e.getMessage());if(notice!=null)notice.setText("Draft not changed");});}});}
    void update(JSONObject d){draft=d;render();}
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
    GradientDrawable bg(int c,float r){GradientDrawable d=new GradientDrawable();d.setColor(c);d.setCornerRadius(dp(r));return d;}
    TextView text(LinearLayout p,String s,int size,int color,boolean bold){TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(color);if(bold)v.setTypeface(Typeface.DEFAULT,Typeface.BOLD);v.setPadding(0,dp(3),0,dp(3));p.addView(v,new LinearLayout.LayoutParams(-1,-2));return v;}
    LinearLayout col(LinearLayout p,int color){LinearLayout v=new LinearLayout(this);v.setOrientation(1);v.setPadding(dp(16),dp(14),dp(16),dp(14));v.setBackground(bg(color,20));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(12);p.addView(v,lp);return v;}
    LinearLayout row(LinearLayout p){LinearLayout v=new LinearLayout(this);v.setOrientation(0);v.setGravity(Gravity.CENTER_VERTICAL);p.addView(v,new LinearLayout.LayoutParams(-1,-2));return v;}
    Button btn(LinearLayout p,String s,boolean primary,Runnable run){Button b=new Button(this);b.setAllCaps(false);b.setText(s);b.setTextSize(16);b.setTextColor(primary?BG:TEXT);b.setBackground(bg(primary?ACCENT:PANEL2,13));b.setMinHeight(dp(48));b.setPadding(dp(10),dp(8),dp(10),dp(8));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(7);p.addView(b,lp);b.setOnClickListener(v->run.run());return b;}
    void headline(String t,String desc){text(body,t,30,TEXT,true);if(!desc.isEmpty())text(body,desc,15,MUTED,false);}
    void label(LinearLayout p,String s){text(p,s,13,MUTED,true);}
    void centered(LinearLayout p,String s,int size,int color){text(p,s,size,color,true).setGravity(Gravity.CENTER);}
    void openOther(){String target=school?PET:SCHOOL;try{Intent i=new Intent();i.setComponent(new ComponentName(target,CLASS));startActivity(i);}catch(Exception e){toast("Install the companion application to open it.");}}
    void gotoTab(int n){tab=n;render();}
    JSONArray rows(){JSONArray r=draft.optJSONArray("rows");return r==null?new JSONArray():r;}
    int val(String k){return status.optInt(k,0);}
    String stat(String k){return status.isNull(k)?"—":status.optString(k,"—");}
    void render(){
        root=new LinearLayout(this);root.setOrientation(1);root.setBackgroundColor(BG);
        LinearLayout header=row(root);header.setPadding(dp(18),dp(8),dp(18),dp(6));
        TextView logo=new TextView(this);logo.setText(school?"📚  Zeddy Workshop":"🐣  MyZeddy");logo.setTextColor(ACCENT);logo.setTextSize(21);logo.setTypeface(Typeface.DEFAULT,Typeface.BOLD);header.addView(logo,new LinearLayout.LayoutParams(0,-2,1));
        TextView reload=new TextView(this);reload.setText("↻");reload.setTextSize(26);reload.setTextColor(TEXT);reload.setGravity(Gravity.CENTER);header.addView(reload,new LinearLayout.LayoutParams(dp(48),dp(48)));reload.setContentDescription("Refresh");reload.setOnClickListener(v->refresh());
        scroll=new ScrollView(this);scroll.setFillViewport(true);body=new LinearLayout(this);body.setOrientation(1);body.setPadding(dp(16),dp(4),dp(16),dp(18));scroll.addView(body);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        notice=text(body,busy?"Connecting to your Zeddy…":online?"Local connection • Development preview":"Not connected",12,online?GREEN:MUTED,false);
        if(!online){if(!busy){text(body,fail==null?"Local bridge unavailable":fail,16,ERROR,false);btn(body,"Try again",true,()->refresh());}}
        else if(school){
            if(tab==0)schoolHome();else if(tab==1)editor();else if(tab==2)review();else if(tab==3)queueHome();else settings();
        } else {if(tab==0)petHome();else if(tab==1)talk();else if(tab==2)brain();else settings();}
        nav=row(root);nav.setBackgroundColor(PANEL);
        String[] names=school?new String[]{"🏫\nSchool","✏️\nLessons","📋\nReview","🗂️\nQueue","⚙️\nSettings"}:new String[]{"🏠\nHome","💬\nTalk","🧠\nBrain","⚙️\nSettings"};
        for(int i=0;i<names.length;i++){final int k=i;TextView v=new TextView(this);v.setText(names[i]);v.setTextColor(tab==i?ACCENT:MUTED);v.setTextSize(13);v.setGravity(Gravity.CENTER);v.setPadding(0,dp(12),0,dp(12));nav.addView(v,new LinearLayout.LayoutParams(0,dp(65),1));v.setOnClickListener(w->gotoTab(k));}
        setContentView(root);
    }
    void control(String action,JSONObject args,String explanation){
        JSONObject request=obj("action",action);try{request.put("arguments",args);}catch(Exception ignored){}
        act("engine-preview",request,p->{if(!p.optBoolean("authorized")){toast("Owner authorization required. No changes made.");return;}
            new AlertDialog.Builder(this).setTitle("Confirm "+action).setMessage(explanation).setNegativeButton("Cancel",null).setPositiveButton("Confirm",(d,w)->{
                try{request.put("approval",p.optString("approval"));}catch(Exception ignored){}
                act("engine-execute",request,res->{toast(res.optString("message"));refresh();});
            }).show();
        });
    }
    void releaseNext(){act("release-preview",new JSONObject(),p->{
        if(!p.optBoolean("authorized")){toast("Owner authorization required. No release made.");return;}
        String m="Release exactly the reviewed 100 lessons. No training starts. ";
        if(p.optBoolean("birth"))m+="Seed 0 · STOP 0.500 · Space 0.055.";
        else if(!p.optBoolean("exam_passed"))m+="Previous exam did not pass. Continuing can weaken prior learning. Review the result before choosing.";
        new AlertDialog.Builder(this).setTitle("Release next set?").setMessage(m).setNegativeButton("Cancel",null).setPositiveButton("Release",(d,w)->{
            JSONObject a=obj("approval",p.optString("approval"));try{a.put("accept_failed_exam",!p.optBoolean("birth")&&!p.optBoolean("exam_passed"));}catch(Exception ignored){}
            act("release-execute",a,r->{toast("Set released. Training has not started.");refresh();});
        }).show();
    });}
    void petHome(){
        headline("Meet your Zeddy","");
        LinearLayout c=col(body,PANEL);
        centered(c,status.optBoolean("unborn")?"🥚":status.optBoolean("running")?"📚":!status.isNull("waiting_sleep")?"💤":"🐣",92,ACCENT);
        centered(c,"Zeddy",26,TEXT);centered(c,status.optBoolean("unborn")?"Waiting for birth":status.optBoolean("running")?"Learning":!status.isNull("waiting_sleep")?"Waiting for Sleep":"Ready to review",17,GREEN);
        centered(c,"Seed "+(status.isNull("seed")?"0 (planned)":stat("seed")),14,MUTED);
        LinearLayout numbers=row(c);metric(numbers,"Lessons",status.isNull("saved")?"0":stat("saved"));metric(numbers,"Pathways",stat("weights"));metric(numbers,"Sleeps",stat("sleeps"));
        if(status.optBoolean("running"))btn(body,"🛑 Stop + save",false,()->control("stop",new JSONObject(),"Stops at the next committed 25-lesson save."));
        else if(status.optBoolean("released")){
            if(!status.isNull("waiting_sleep"))btn(body,"💤 Approve waiting Sleep",true,()->control("sleep",new JSONObject(),"Approves exactly this saved Sleep. Start separately to run it."));
            btn(body,"▶ Start / resume",true,()->control("start",new JSONObject(),"Start the released lessons only. Engine limits remain enabled."));
        }
        btn(body,"📚  Teach Zeddy",true,()->openOther());
        btn(body,"🧠  Explore brain",false,()->gotoTab(2));
        btn(body,"📤  Save run report",false,()->reportPicker());
        LinearLayout j=col(body,PANEL);text(j,"📖 Life journal",20,TEXT,true);
        text(j,status.optBoolean("unborn")?"No learning events yet. The first real milestone will appear after birth.":"Recorded save: "+stat("saved"),15,MUTED,false);
        LinearLayout ref=col(body,PANEL);text(ref,"🤖 Reference Zeddy",19,TEXT,true);text(ref,"A verified pretrained reference is not available yet.",14,MUTED,false);
    }
    void metric(LinearLayout r,String label,String v){LinearLayout c=new LinearLayout(this);c.setOrientation(1);c.setGravity(Gravity.CENTER);r.addView(c,new LinearLayout.LayoutParams(0,-2,1));centered(c,v,23,ACCENT);centered(c,label,12,MUTED);}
    void talk(){headline("Talk to Zeddy","Ask the latest committed brain.");
        LinearLayout c=col(body,PANEL);centered(c,"💬",52,TEXT);
        if(status.optBoolean("unborn"))text(c,"Zeddy has not been born yet.",19,TEXT,true);
        else {EditText q=input(c,"Ask Zeddy");btn(c,"Ask",true,()->act("talk",obj("question",q.getText().toString()),r->new AlertDialog.Builder(this).setTitle("Zeddy · save "+r.optInt("step")).setMessage(r.optString("answer")+"\n\n"+(r.optBoolean("eos")?"Learned STOP":"Observation cutoff — no learned STOP")+"\nBytes: "+r.optString("hex")).setPositiveButton("Close",null).show()));}
    }
    void brain(){headline("Inside the brain","Measured development, not pretend milestones.");LinearLayout c=col(body,PANEL);centered(c,"🧠",64,TEXT);
        if(status.optBoolean("unborn"))text(c,"No learned pathways yet.",16,MUTED,false);else btn(c,"View pathways",true,()->brainPage(0));
    }
    void brainPage(int offset){act("brain",obj("offset",offset),r->{StringBuilder b=new StringBuilder("Save "+r.optInt("step")+" · "+r.optInt("weights")+" pathways\n"+r.optString("families")+"\n\n");JSONArray a=r.optJSONArray("pathways");for(int i=0;a!=null&&i<a.length();i++){JSONObject x=a.optJSONObject(i);b.append(x.optString("key")).append("  ").append(x.optString("weight")).append("\n");}AlertDialog.Builder d=new AlertDialog.Builder(this).setTitle("Pathway map").setMessage(b.toString()).setNegativeButton("Close",null);if(!r.isNull("next_offset"))d.setPositiveButton("Next 100",(x,y)->brainPage(r.optInt("next_offset")));d.show();});}
    void schoolHome(){headline("Zeddy's school","One set at a time, then we review.");
        LinearLayout c=col(body,PANEL);text(c,"📚  "+draft.optString("title","My next set"),22,TEXT,true);int n=rows().length();text(c,n+" / 100 lessons drafted",18,ACCENT,true);
        ProgressBar bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);bar.setMax(100);bar.setProgress(n);bar.setProgressTintList(android.content.res.ColorStateList.valueOf(ACCENT));c.addView(bar,new LinearLayout.LayoutParams(-1,dp(12)));
        for(int i=0;i<4;i++)text(c,(n>=(i+1)*25?"✅":"📖")+" Packet "+(i+1)+"   "+Math.max(0,Math.min(25,n-i*25))+" / 25",15,MUTED,false);
        btn(c,"Review lessons",true,()->gotoTab(2));
        btn(body,"🐣  Load the approved first character set",false,()->new AlertDialog.Builder(this).setTitle("Load Set 1 draft?").setMessage("Replaces the current draft only. The engine will not release or train it.").setNegativeButton("Cancel",null).setPositiveButton("Load",(d,w)->act("draft-first",obj("replace",true),this::update)).show());
        btn(body,"✏️  Write a question and answer",false,()->gotoTab(1));
        btn(body,"🎲  Generate checked questions",false,()->generator());
        btn(body,"📥  Import Markdown lesson pack",false,()->importPack());
        btn(body,"📤  Export draft as Markdown",false,()->act("draft-export",new JSONObject(),this::saveDocument));
        btn(body,"🗂️  Plan up to four runs",false,()->gotoTab(3));
        btn(body,"🏠  Return to Zeddy",false,()->openOther());}
    EditText input(LinearLayout p,String hint){EditText e=new EditText(this);e.setTextColor(TEXT);e.setHintTextColor(MUTED);e.setTextSize(18);e.setHint(hint);e.setBackground(bg(PANEL2,12));e.setPadding(dp(12),dp(12),dp(12),dp(12));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(8);p.addView(e,lp);return e;}
    void editor(){headline("Teach a lesson","The engine checks each draft against its curriculum rules.");
        LinearLayout c=col(body,PANEL);
        label(c,"Question");EditText q=input(c,"e.g. 🍎");
        label(c,"Answer");EditText a=input(c,"e.g. Apple");
        CheckBox copy=new CheckBox(this);copy.setText("Copy one character exactly");copy.setTextColor(TEXT);c.addView(copy);
        btn(c,"Add lesson",true,()->{JSONObject o=new JSONObject();try{o.put("question",q.getText().toString());o.put("answer",copy.isChecked()?q.getText().toString():a.getText().toString());o.put("kind",copy.isChecked()?"1b-solo":"manual");}catch(Exception ignored){}act("draft-add",o,d->{update(d);toast("Lesson saved in your draft.");});});
        text(c,rows().length()+" / 100 draft lessons",14,MUTED,false);btn(body,"Review the set",false,()->gotoTab(2));}
    void review(){headline("Review your set","Four packets of 25 lessons. No automatic continuation.");JSONArray r=rows();LinearLayout c=col(body,PANEL);
        LinearLayout selection=row(c);for(int i=0;i<4;i++){final int p=i;TextView v=new TextView(this);v.setText("Packet "+(i+1));v.setGravity(Gravity.CENTER);v.setTextSize(13);v.setTextColor(packet==i?ACCENT:MUTED);v.setPadding(0,dp(12),0,dp(12));selection.addView(v,new LinearLayout.LayoutParams(0,-2,1));v.setOnClickListener(w->{packet=p;render();});}
        if(r.length()<=packet*25)text(c,"No lessons in this packet yet.",16,MUTED,false);
        for(int i=packet*25;i<Math.min(r.length(),(packet+1)*25);i++){final int index=i;JSONArray a=r.optJSONArray(i);if(a==null)continue;LinearLayout line=row(c);TextView v=new TextView(this);v.setText((i+1)+".  "+a.optString(1)+"  →  "+a.optString(2));v.setTextColor(TEXT);v.setTextSize(18);v.setPadding(0,dp(10),0,dp(10));line.addView(v,new LinearLayout.LayoutParams(0,-2,1));TextView del=new TextView(this);del.setText("✕");del.setTextSize(18);del.setTextColor(MUTED);del.setGravity(Gravity.CENTER);line.addView(del,new LinearLayout.LayoutParams(dp(42),dp(48)));del.setContentDescription("Delete lesson "+(i+1));del.setOnClickListener(w->new AlertDialog.Builder(this).setTitle("Delete this draft lesson?").setNegativeButton("Cancel",null).setPositiveButton("Delete",(d,b)->act("draft-delete",obj("index",index),this::update)).show());}
        btn(body,"📤  Export lesson pack",false,()->act("draft-export",new JSONObject(),this::saveDocument));
        btn(body,"🗂️  Add complete set to queue",true,()->act("queue-preview",new JSONObject(),checked->previewDialog("Queue checked set",checked,()->act("queue-add",obj("approved_sha256",checked.optString("sha256")),d->{draft=d;tab=3;render();}))));
        btn(body,"✅  Validate draft",true,()->act("draft-check",new JSONObject(),d->new AlertDialog.Builder(this).setTitle("Draft validation passed").setMessage(d.optInt("count")+" lessons · "+d.optInt("complete_packets")+" complete packets\n"+d.optInt("exams_checked")+" sealed exams checked without revealing content.\n"+(d.optBoolean("complete_set")?"Complete 100-lesson draft.":"Complete the set before release.")).setPositiveButton("OK",null).show()));
        LinearLayout hold=col(body,PANEL);text(hold,"🔒 Owner approval required",19,ACCENT,true);text(hold,status.optString("hold_reason"),14,MUTED,false);
    }
    void settings(){headline("Settings","Shared by MyZeddy and Workshop.");LinearLayout c=col(body,PANEL);
        text(c,"🐣  Model: "+status.optString("run"),18,TEXT,true);text(c,"Planned Seed 0 · local only",14,MUTED,false);
        text(c,"🎯 Learning settings",19,TEXT,true);text(c,"STOP: "+(status.isNull("stop_share")?"0.500 (planned)":stat("stop_share"))+"\nSpace: "+(status.isNull("space_share")?"0.055 (planned)":stat("space_share")),16,ACCENT,false);text(c,"The authorized values will be applied at birth. Changes require owner authorization.",14,MUTED,false);
        if(status.optBoolean("released")){for(String key:new String[]{"stop_share","space_share"})btn(c,"Adjust "+key,false,()->{EditText v=new EditText(this);v.setInputType(8194);new AlertDialog.Builder(this).setTitle(key+" (engine caps apply)").setView(v).setNegativeButton("Cancel",null).setPositiveButton("Review",(x,y)->{try{JSONObject a=obj("name",key);a.put("value",Double.parseDouble(v.getText().toString()));control("set",a,"Change this share at the committed pause. The engine checks the cap.");}catch(Exception e){toast("Enter a valid number.");}}).show();});}
        LinearLayout ai=col(body,PANEL);text(ai,"🤖 Assistant connection",19,TEXT,true);text(ai,"Optional · not connected. Manual use is available. Provider connectors require separate scoped authorization.",15,MUTED,false);
        LinearLayout d=col(body,PANEL);Switch sw=new Switch(this);sw.setText("🛠️ Developer Options");sw.setTextColor(TEXT);sw.setTextSize(17);sw.setChecked(draft.optBoolean("developer"));d.addView(sw);sw.setOnCheckedChangeListener((b,v)->act("developer",obj("enabled",v),this::update));
        if(draft.optBoolean("developer")){text(d,"Developer laboratory · read only",18,ACCENT,true);text(d,"Engine status: "+(status.optBoolean("running")?"Running":"Stopped")+"\nStop limit: "+stat("stop_at")+"\nWaiting Sleep: "+stat("waiting_sleep")+"\nShare mode: "+stat("share_mode"),15,MUTED,false);btn(d,"Refresh diagnostics",false,()->refresh());if(status.optBoolean("released")){btn(d,"Pre-Sleep pause "+(status.optBoolean("presleep_pause")?"off":"on"),false,()->control("presleep",obj("enabled",!status.optBoolean("presleep_pause")),"Stops before consolidation for review."));if(status.optBoolean("running"))btn(d,"Stop now",false,()->control("stop-now",new JSONObject(),"Uncommitted lessons will replay on resume."));if(status.optBoolean("stop_waiting"))btn(d,"Clear stop request",false,()->control("clear-stop",new JSONObject(),"Archive the stale stop request."));if(status.optBoolean("growth_pause"))btn(d,"Allow +50 growth",false,()->control("growth",obj("amount",50),"Approve the engine’s waiting growth request."));}}
        btn(body,"📤  Save pre/during/post report",false,()->reportPicker());
        btn(body,school?"🏠 Open MyZeddy":"📚 Open Workshop",false,()->openOther());
    }
    void reportPicker(){new AlertDialog.Builder(this).setTitle("Save run report").setItems(new String[]{"Before run (pre)","During run (latest committed save)","After run (post)"},(d,w)->act("run-report",obj("phase",new String[]{"pre","during","post"}[w]),this::saveDocument)).setNegativeButton("Cancel",null).show();}
    void importPack(){if(busy)return;documentPending=true;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");try{startActivityForResult(i,PICK_MD);}catch(Exception e){documentPending=false;toast("No file picker available.");}}
    void saveDocument(JSONObject d){pendingMd=d.optString("markdown");if(pendingMd.isEmpty()){toast("There is no report to save.");return;}
        Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("text/markdown");i.putExtra(Intent.EXTRA_TITLE,d.optString("filename","Zeddy.md"));documentPending=true;
        try{startActivityForResult(i,SAVE_MD);}catch(Exception e){documentPending=false;pendingMd="";toast("No file saver available.");}}
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);documentPending=false;
        if(result!=RESULT_OK||data==null||data.getData()==null){pendingMd="";return;}
        final Uri uri=data.getData();
        if(req==SAVE_MD){final String md=pendingMd;pendingMd="";busy=true;io.execute(()->{try(OutputStream o=getContentResolver().openOutputStream(uri,"wt")){if(o==null)throw new IOException("Cannot open file");o.write(md.getBytes(StandardCharsets.UTF_8));o.flush();runOnUiThread(()->{busy=false;toast("Markdown saved. You can upload it to GPT or Claude.");});}catch(Exception e){runOnUiThread(()->{busy=false;toast("Save failed: "+e.getMessage());});}});return;}
        if(req!=PICK_MD)return;busy=true;io.execute(()->{try(InputStream in=getContentResolver().openInputStream(uri)){if(in==null)throw new IOException("Cannot open file");ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=in.read(buf))!=-1){if(b.size()+n>65536)throw new IOException("Markdown exceeds 64 KiB");b.write(buf,0,n);}String md=StandardCharsets.UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(b.toByteArray())).toString();
            runOnUiThread(()->{busy=false;JSONObject args=obj("markdown",md);act("import-check",args,r->previewDialog("Import checked lessons",r,()->{try{args.put("approved_sha256",r.optString("sha256"));}catch(Exception ignored){}act("draft-import",args,this::update);}));});
        }catch(Exception e){runOnUiThread(()->{busy=false;toast("Import failed: "+e.getMessage());});}});
    }
    void previewDialog(String title,JSONObject checked,Runnable accept){JSONArray rows=checked.optJSONArray("rows");if(rows==null||rows.length()==0){toast("No eligible lessons.");return;}StringBuilder text=new StringBuilder(rows.length()+" checked lessons. "+(title.startsWith("Queue")?"This saves a planned run, not a released set.":"This only adds to the draft.")+"\n\n");
        for(int i=0;i<rows.length();i++){JSONArray row=rows.optJSONArray(i);if(row!=null)text.append(i+1).append(". ").append(row.optString(1)).append(" → ").append(row.optString(2)).append("\n");}
        new AlertDialog.Builder(this).setTitle(title).setMessage(text.toString()).setNegativeButton("Cancel",null).setPositiveButton(title.startsWith("Queue")?"Add to queue":"Add to draft",(a,b)->accept.run()).show();
    }
    void generator(){int available=100-rows().length();if(available<=0){toast("This set is already full.");return;}
        LinearLayout form=new LinearLayout(this);form.setOrientation(1);form.setPadding(dp(20),dp(8),dp(20),dp(8));
        label(form,"Number of new questions (1–"+available+")");EditText count=input(form,"25");count.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);count.setText(String.valueOf(Math.min(25,available)));
        label(form,"Character byte group");Spinner group=new Spinner(this);group.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Mixed (4 → 1)","1 byte","2 bytes","3 bytes","4 bytes"}));form.addView(group);
        label(form,"Lesson format");Spinner style=new Spinner(this);style.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Plain copy","Character + period","Character + space + period"}));form.addView(style);
        text(form,"Uses approved character inventory. Skips questions already built, drafted or sealed. Identical review lessons can still be added manually.",14,MUTED,false);
        new AlertDialog.Builder(this).setTitle("Generate new questions").setView(form).setNegativeButton("Cancel",null).setPositiveButton("Check preview",(d,w)->{try{int n=Integer.parseInt(count.getText().toString());JSONObject a=new JSONObject();a.put("count",n);a.put("bytes",new String[]{"all","1","2","3","4"}[group.getSelectedItemPosition()]);a.put("style",new String[]{"plain","period","space-period"}[style.getSelectedItemPosition()]);
            act("generate-check",a,r->previewDialog("Generated questions",r,()->{try{a.put("approved_sha256",r.optString("sha256"));}catch(Exception ignored){}act("draft-generate",a,this::update);}));
        }catch(Exception e){toast("Enter a valid question count.");}}).show();
    }

    JSONArray queued(){JSONArray q=draft.optJSONArray("queue");return q==null?new JSONArray():q;}
    void queueHome(){headline("Run queue","Plan up to four sequential 100-question sets for the same Zeddy.");
        JSONArray q=queued();LinearLayout summary=col(body,PANEL);text(summary,q.length()+" / 4 runs planned",24,ACCENT,true);
        text(summary,"Held · Explicit release and start",15,GREEN,true);
        text(summary,"Each run: 4 packets × 25 → committed Sleep → sealed exam → next decision.",15,MUTED,false);
        String mode=draft.optString("queue_mode","review");text(summary,mode.equals("sequence")?"Selected: sequential after checks":"Selected: review after every set",16,TEXT,true);
        btn(summary,"Choose advance mode",false,()->new AlertDialog.Builder(this).setTitle("After each completed set").setItems(new String[]{"Review first (recommended)","Sequential after checks"},(dlg,w)->{
            if(w==0)act("queue-mode",obj("mode","review"),this::update);
            else new AlertDialog.Builder(this).setTitle("Sequential runs").setMessage("Later sets may stop reinforcing earlier learning or introduce new errors. Only preapproved sets can advance after a committed Sleep and completed exam, and the queue must hold on warnings, failures, an intervention or missing approval. Review mode is safer. Automatic execution is not enabled until its separate verification passes.").setNegativeButton("Cancel",null).setPositiveButton("Select",(a,b)->{JSONObject x=obj("mode","sequence");try{x.put("confirm",true);}catch(Exception ignored){}act("queue-mode",x,this::update);}).show();
        }).setNegativeButton("Cancel",null).show());
        JSONObject anchor=draft.optJSONObject("queue_anchor");int base=anchor==null?status.optInt("lessons"):anchor.optInt("base");
        for(int i=0;i<q.length();i++){JSONObject e=q.optJSONObject(i);if(e==null)continue;final String id=e.optString("id");final int number=i+1;LinearLayout card=col(body,PANEL);
            text(card,"Run "+number+" · Lessons "+(base+i*100+1)+"–"+(base+(i+1)*100),19,TEXT,true);
            text(card,e.optString("title")+" · 100 verified-at-add questions",15,MUTED,false);
            text(card,e.isNull("exam")?"Exam assignment pending":"Exam: "+e.optString("exam"),14,e.isNull("exam")?ACCENT:GREEN,false);
            btn(card,"Choose sealed exam",false,()->act("engine-exams",new JSONObject(),res->{JSONArray exams=res.optJSONArray("exams");if(exams==null)return;String[] names=new String[exams.length()];for(int j=0;j<names.length;j++)names[j]=exams.optJSONObject(j).optString("label");new AlertDialog.Builder(this).setTitle("Choose sealed exam (contents hidden)").setItems(names,(d,w)->{JSONObject args=obj("id",id);try{args.put("exam",exams.optJSONObject(w).optString("id"));}catch(Exception ignored){}act("queue-assign-exam",args,this::update);}).show();}));
            btn(card,"View questions",false,()->act("queue-get",obj("id",id),res->{JSONArray rs=res.optJSONArray("rows");StringBuilder msg=new StringBuilder();for(int n=0;rs!=null&&n<rs.length();n++){JSONArray r=rs.optJSONArray(n);if(r!=null)msg.append(n+1).append(". ").append(r.optString(1)).append(" → ").append(r.optString(2)).append("\n");}new AlertDialog.Builder(this).setTitle("Run "+number+" draft").setMessage(msg.toString()).setPositiveButton("Close",null).show();}));
            btn(card,"Export set",false,()->act("queue-export",obj("id",id),this::saveDocument));
            if(i>0)btn(card,"↑ Move earlier",false,()->moveSet(id,-1));if(i+1<q.length())btn(card,"↓ Move later",false,()->moveSet(id,1));
            btn(card,"Remove / return to draft",false,()->new AlertDialog.Builder(this).setTitle("Remove planned run "+number+"?").setMessage("This changes only the planned queue. It does not undo learned weights or delete a checkpoint. Return to draft if you want to edit the questions, or archive the draft.").setNegativeButton("Cancel",null).setNeutralButton("Archive",(a,b)->removeSet(id,false)).setPositiveButton("Return to draft",(a,b)->removeSet(id,true)).show());
        }
        if(q.length()==0)text(body,"No queued runs yet. Complete a 100-question draft and add it from Review.",16,MUTED,false);
        btn(body,"📋 Add from Review",true,()->gotoTab(2));
        if(q.length()>0)btn(body,"✅ Recheck entire queue",false,()->act("queue-check",new JSONObject(),d->new AlertDialog.Builder(this).setTitle("Queue validation passed").setMessage(d.optInt("count")+" planned questions\n"+d.optInt("exams_checked")+" sealed exams checked. No release or training occurred.").setPositiveButton("OK",null).show()));
        if(q.length()>0)btn(body,"Release next reviewed set",true,()->releaseNext());
        btn(body,"🛑 Keep queue on hold",false,()->act("queue-hold",obj("held",true),this::update));
        btn(body,"ℹ️ Intervention and rollback explained",false,()->new AlertDialog.Builder(this).setTitle("Control your Zeddy").setMessage("HOLD: prevents the next set from starting. No learned work is removed.\n\nSTOP + SAVE: ends at the next committed 25-lesson checkpoint; the current Sleep may finish first.\n\nPRE-SLEEP PAUSE: stop before consolidation and examine the saved awake state. Requires exact approval to continue.\n\nSTOP NOW (developer): work since the last committed save can be repeated on resume.\n\nROLLBACK: choosing an earlier committed checkpoint abandons later learned progress on the active path. Preserve the later history and create an explicit authorized restore/fork. Restarting from zero with changed prior materials uses a new seed. Rollback is not yet implemented; this preview never deletes saves or changes weights.").setPositiveButton("Understood",null).show());
    }
    void moveSet(String id,int dir){JSONObject a=obj("id",id);try{a.put("direction",dir);}catch(Exception ignored){}act("queue-move",a,this::update);}
    void removeSet(String id,boolean restore){JSONObject a=obj("id",id);try{a.put("confirm",true);a.put("restore",restore);}catch(Exception ignored){}act("queue-remove",a,this::update);}

}
