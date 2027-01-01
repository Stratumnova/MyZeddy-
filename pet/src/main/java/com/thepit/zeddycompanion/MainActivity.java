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
    int BG=0xff100e13, PANEL=0xff211c26, PANEL2=0xff2d2634, TEXT=0xfff7eee3, MUTED=0xffc1b6c4, ACCENT=0xffffbb70, GREEN=0xff9de3b2, ERROR=0xffff9797;
    String PET,SCHOOL,pair; static final String CLASS="com.thepit.zeddycompanion.MainActivity";

    final ExecutorService io=Executors.newSingleThreadExecutor();
    LinearLayout root, body, nav; TextView notice; ScrollView scroll;
    JSONObject status=new JSONObject(),draft=new JSONObject(); boolean school, online=false,busy=false,helpOpen=false,examOpen=false; int tab=0,packet=0; final ScreenHistory history=new ScreenHistory();
    String fail="";
    static final int PICK_MD=40,SAVE_MD=41,PICK_WORKSPACE=42,SAVE_BACKUP=43,PICK_BACKUP=44,SAVE_SCAN=45,SAVE_EMOJI=46,PICK_EXAM=47; boolean documentPending=false; String pendingMd="",pendingBackupHash="",pendingScanHash="",emojiA="🐣",emojiB="💚";
    interface Result {void run(JSONObject data);}
    int dp(float v){return Math.round(v*getResources().getDisplayMetrics().density);}
    @Override public void onCreate(Bundle b){super.onCreate(b);pair=getPackageName().substring(0,getPackageName().lastIndexOf("."));PET=pair+".pet";SCHOOL=pair+".school";school=getPackageName().equals(SCHOOL);
        if(pair.endsWith(".standalone")){BG=0xff0b1921;PANEL=0xff132b36;PANEL2=0xff1a3947;ACCENT=0xff66e0cf;GREEN=0xffb2e5ff;}
        if(b!=null){pendingBackupHash=b.getString("backup.hash","");pendingScanHash=b.getString("scan.hash","");emojiA=b.getString("emoji.a","🐣");emojiB=b.getString("emoji.b","💚");tab=b.getInt("nav.tab",0);packet=b.getInt("nav.packet",0);helpOpen=b.getBoolean("nav.help",false);examOpen=b.getBoolean("nav.exam",false);history.restore(b.getIntArray("nav.history"));}
        if(b==null&&school&&getIntent().getBooleanExtra("open_queue",false))tab=3;
        getWindow().setStatusBarColor(BG);getWindow().setNavigationBarColor(BG);refresh();}
    @Override protected void onResume(){super.onResume(); if(root!=null&&!busy&&!documentPending)refresh();}
    @Override protected void onDestroy(){io.shutdownNow();super.onDestroy();}
    JSONObject obj(String k,Object v){JSONObject o=new JSONObject();try{o.put(k,v);}catch(Exception ignored){}return o;}
    JSONObject call(String action,JSONObject args) throws Exception {
        Bundle extras=new Bundle();extras.putString("args",args.toString());
        Bundle response=getContentResolver().call(Uri.parse("content://"+pair+".engine"),action,null,extras);
        if(response==null)throw new IOException("Install and open MyZeddy first.");
        JSONObject r=new JSONObject(response.getString("response","{}"));
        if(!r.optBoolean("ok"))throw new IOException(r.optString("error","Request refused"));
        return r.getJSONObject("data");
    }
    void refresh(){if(busy)return;busy=true;render();io.execute(()->{
        try{JSONObject s=call("status",new JSONObject());JSONObject d=call("draft",new JSONObject());runOnUiThread(()->{status=s;draft=d;online=true;busy=false;fail="";render();});}
        catch(Exception e){runOnUiThread(()->{online=false;busy=false;fail=e.getMessage();render();});}
    });}
    void act(String a,JSONObject args,Result cb){if(busy||!online)return;busy=true;if(notice!=null)notice.setText("Checking…");
        io.execute(()->{try{JSONObject d=call(a,args);runOnUiThread(()->{busy=false;cb.run(d);});}
            catch(Exception e){runOnUiThread(()->{busy=false;toast(e.getMessage());if(notice!=null)notice.setText("Check status before trying again");});}});}
    void update(JSONObject d){draft=d;render();}
    void toast(String s){Toast.makeText(this,s,Toast.LENGTH_LONG).show();}
    GradientDrawable bg(int c,float r){GradientDrawable d=new GradientDrawable();d.setColor(c);d.setCornerRadius(dp(r));return d;}
    TextView text(LinearLayout p,String s,int size,int color,boolean bold){TextView v=new TextView(this);v.setText(s);v.setTextSize(size);v.setTextColor(color);if(bold)v.setTypeface(Typeface.DEFAULT,Typeface.BOLD);v.setPadding(0,dp(3),0,dp(3));p.addView(v,new LinearLayout.LayoutParams(-1,-2));return v;}
    LinearLayout col(LinearLayout p,int color){LinearLayout v=new LinearLayout(this);v.setOrientation(LinearLayout.VERTICAL);v.setPadding(dp(16),dp(14),dp(16),dp(14));v.setBackground(bg(color,20));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.bottomMargin=dp(12);p.addView(v,lp);return v;}
    LinearLayout row(LinearLayout p){LinearLayout v=new LinearLayout(this);v.setOrientation(LinearLayout.HORIZONTAL);v.setGravity(Gravity.CENTER_VERTICAL);p.addView(v,new LinearLayout.LayoutParams(-1,-2));return v;}
    Button btn(LinearLayout p,String s,boolean primary,Runnable run){Button b=new Button(this);b.setAllCaps(false);b.setText(s);b.setTextSize(16);b.setTextColor(primary?BG:TEXT);b.setBackground(bg(primary?ACCENT:PANEL2,13));b.setMinHeight(dp(48));b.setPadding(dp(10),dp(8),dp(10),dp(8));LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(7);p.addView(b,lp);b.setOnClickListener(v->run.run());return b;}
    void headline(String t,String desc){text(body,t,30,TEXT,true);if(!desc.isEmpty())text(body,desc,15,MUTED,false);}
    void label(LinearLayout p,String s){text(p,s,13,MUTED,true);}
    void centered(LinearLayout p,String s,int size,int color){text(p,s,size,color,true).setGravity(Gravity.CENTER);}
    void openOther(){String target=school?PET:SCHOOL;try{Intent i=new Intent();i.setComponent(new ComponentName(target,CLASS));startActivity(i);}catch(Exception e){toast("Install the companion application to open it.");}}
    void openQueue(){if(school){gotoTab(3);return;}try{Intent i=new Intent();i.setComponent(new ComponentName(SCHOOL,CLASS));i.putExtra("open_queue",true);startActivity(i);}catch(Exception e){toast("Install Zeddy Workshop first.");}}
    void navigate(int n,int p){if(n==tab&&p==packet)return;history.push(tab,packet);tab=n;packet=p;render();}
    void gotoTab(int n){if(examOpen){examOpen=false;if(n==tab){render();return;}}if(helpOpen){helpOpen=false;if(n==tab){render();return;}}navigate(n,packet);}
    void openHelp(){helpOpen=true;render();}
    @Override public void onBackPressed(){
        if(helpOpen){helpOpen=false;render();return;}
        if(examOpen){examOpen=false;render();return;}
        int previous=history.pop();
        if(previous>=0){tab=previous/4;packet=previous%4;render();}
        else if(tab!=0){tab=0;render();}
        else super.onBackPressed();
    }
    @Override protected void onSaveInstanceState(Bundle b){
        super.onSaveInstanceState(b);b.putString("backup.hash",pendingBackupHash);b.putString("scan.hash",pendingScanHash);b.putString("emoji.a",emojiA);b.putString("emoji.b",emojiB);b.putInt("nav.tab",tab);b.putInt("nav.packet",packet);b.putBoolean("nav.help",helpOpen);b.putBoolean("nav.exam",examOpen);b.putIntArray("nav.history",history.snapshot());
    }
    JSONArray rows(){JSONArray r=draft.optJSONArray("rows");return r==null?new JSONArray():r;}
    int val(String k){return status.optInt(k,0);}
    String stat(String k){return status.isNull(k)?"—":status.optString(k,"—");}
    String emoji(String key,String fallback){JSONObject v=status.optJSONObject("appearance");return v==null?fallback:v.optString(key,fallback);}
    void render(){
        root=new LinearLayout(this);root.setOrientation(LinearLayout.VERTICAL);root.setBackgroundColor(BG);
        LinearLayout header=row(root);header.setPadding(dp(18),dp(8),dp(18),dp(6));
        TextView logo=new TextView(this);logo.setText(helpOpen?"📖  Zeddy101":school?"📚  Zeddy Workshop":"🐣  MyZeddy");logo.setTextColor(ACCENT);logo.setTextSize(21);logo.setTypeface(Typeface.DEFAULT,Typeface.BOLD);header.addView(logo,new LinearLayout.LayoutParams(0,-2,1));
        TextView reload=new TextView(this);reload.setText("↻");reload.setTextSize(26);reload.setTextColor(TEXT);reload.setGravity(Gravity.CENTER);header.addView(reload,new LinearLayout.LayoutParams(dp(48),dp(48)));reload.setContentDescription("Refresh");reload.setOnClickListener(v->refresh());
        TextView help=new TextView(this);help.setText(helpOpen?"✕":"?");help.setTextColor(ACCENT);help.setTextSize(26);help.setGravity(Gravity.CENTER);header.addView(help,new LinearLayout.LayoutParams(dp(48),dp(48)));help.setContentDescription(helpOpen?"Close help":"Zeddy101 help");help.setOnClickListener(v->{if(helpOpen){helpOpen=false;render();}else openHelp();});
        scroll=new ScrollView(this);scroll.setFillViewport(true);body=new LinearLayout(this);body.setOrientation(LinearLayout.VERTICAL);body.setPadding(dp(16),dp(4),dp(16),dp(18));scroll.addView(body);root.addView(scroll,new LinearLayout.LayoutParams(-1,0,1));
        if(helpOpen){helpPage();setContentView(root);return;}
        notice=text(body,busy?"Connecting to your Zeddy…":online?stage():"Not connected",12,online?GREEN:MUTED,false);
        notice.setGravity(Gravity.END);
        if(online&&status.optBoolean("running")&&!busy&&tab==0&&!examOpen){
            TextView line=notice;
            line.postDelayed(()->{if(line==notice&&line.isAttachedToWindow()&&!isFinishing()&&!isDestroyed()&&hasWindowFocus()&&!busy&&tab==0&&!helpOpen&&!examOpen)refresh();},60000);
        }if(!online){if(!busy){text(body,fail==null?"Zeddy is unavailable. Open MyZeddy and try again.":fail,16,ERROR,false);btn(body,"Try again",true,()->refresh());}}
        else if(examOpen){examHome();}
        else if(school){
            if(tab==0)schoolHome();else if(tab==1)editor();else if(tab==2)review();else if(tab==3)queueHome();else settings();
        } else {if(tab==0)petHome();else if(tab==1)talk();else if(tab==2)brain();else settings();}
        nav=row(root);nav.setBackgroundColor(PANEL);
        String[] names=school?new String[]{emoji("school","🏫")+"\nSchool",emoji("lessons","✏️")+"\nLessons",emoji("review","📋")+"\nReview",emoji("queue","🗂️")+"\nQueue",emoji("workshop_settings","⚙️")+"\nSettings"}:new String[]{emoji("home","🏠")+"\nHome",emoji("talk","💬")+"\nChat",emoji("brain","🧠")+"\nBrain",emoji("settings","⚙️")+"\nSettings"};
        for(int i=0;i<names.length;i++){final int k=i;TextView v=new TextView(this);v.setText(names[i]);v.setTextColor(tab==i?ACCENT:MUTED);v.setTextSize(13);v.setGravity(Gravity.CENTER);v.setPadding(0,dp(12),0,dp(12));nav.addView(v,new LinearLayout.LayoutParams(0,dp(65),1));v.setOnClickListener(w->gotoTab(k));}
        setContentView(root);
    }
    void visit(String url){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse(url)));}catch(Exception e){toast(url);}}
    void support(String page){visit("https://myzeddy.neocities.org/"+page);}
    String stage(){
        if(!hatched())return "Waiting to hatch";
        if(!status.isNull("waiting_sleep"))return "Paused before Sleep";
        if(status.optBoolean("growth_pause"))return "Review growth";
        if(status.optBoolean("stop_waiting"))return "Stopping at next save";
        if(status.optString("run_phase").equals("exam_recovery_required"))return "Exam needs review";
        if(status.optBoolean("run_complete"))return "Set "+val("saved")/100+" complete · Review exam";
        if(status.optBoolean("running")){
            if(status.optBoolean("at_set_boundary"))return "Checking sealed exam";
            String eta=status.optString("estimate");
            return (status.optBoolean("sleeping")?"Sleep":"Learning")+" · Set "+(1+val("saved")/100)+" · Saved "+val("saved")+"/"+val("lessons")+"\n"+eta+" · Speed varies";
        }
        if(status.optBoolean("launch_pending"))return "Starting";
        if(status.optBoolean("released"))return "Ready to train · Save "+val("saved")+" / "+val("lessons");
        return queued().length()>0?"Ready for release":"Choose your first set";
    }
    String examText(JSONObject r){
        StringBuilder b=new StringBuilder("Set ending at "+r.optInt("step")+"\nCorrect answer and learned stop\n");
        JSONArray a=r.optJSONArray("subjects");
        if(a!=null)for(int i=0;i<a.length();i++){JSONObject x=a.optJSONObject(i);if(x!=null)b.append("Subject ").append(i+1).append("    ").append(x.optInt("free")).append(" / ").append(x.optInt("n")).append("\n");}
        return b.append("Pass line 65% in each subject.").toString();
    }
    void guided(){
        String[] titles={"First steps","Letters and numbers","Symbols","Unicode","Emoji","Heavy front load","Shared pathways","Short words","Mixed practice"};
        String[] notes={"Begin with one character, then try short cues.","Copy a letter or digit after a cue.","Practice literal punctuation.","Practice two and three byte characters.","Practice four byte characters.","Copy four symbols in rotating byte order. A challenging experimental start.","Find one character at the end or before a marker.","Copy short words and learn when to stop.","Rotate the other eight subjects."};
        LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(dp(22),dp(8),dp(22),0);
        Spinner choose=new Spinner(this);choose.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,titles));panel.addView(choose);
        TextView sample=text(panel,notes[0],16,TEXT,false);
        choose.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){public void onItemSelected(AdapterView<?> p,View v,int i,long id){sample.setText(notes[i]);}public void onNothingSelected(AdapterView<?> p){}});
        text(panel,"100 lessons + 100 unseen exam prompts. Random choices can change speed, pathways and results.",15,MUTED,false);
        EditText seed=input(panel,"Optional lesson seed");seed.setInputType(2);
        ScrollView frame=new ScrollView(this);frame.addView(panel);
        new AlertDialog.Builder(this).setTitle("Learning path").setView(frame).setNegativeButton("Cancel",null).setPositiveButton("Preview lessons",(d,w)->{
            JSONObject a=obj("topic",choose.getSelectedItemPosition());
            try{if(seed.length()>0)a.put("seed",Integer.parseInt(seed.getText().toString()));}catch(Exception err){toast("Use 0 to 2147483647");return;}
            act("guided-preview",a,r->{
                StringBuilder b=new StringBuilder("Lesson seed "+r.optString("seed")+" · 4 packets of 25. This seals a private exam and queues the set. Release and Start stay separate.\n");
                JSONArray list=r.optJSONArray("rows");
                for(int i=0;i<list.length();i++){JSONArray x=list.optJSONArray(i);b.append("\n").append(i+1).append(". ").append(x.optString(1)).append(" → ").append(x.optString(2));}
                new AlertDialog.Builder(this).setTitle("Review "+titles[a.optInt("topic")]).setMessage(b.toString()).setNegativeButton("Cancel",null).setPositiveButton("Seal and queue",(dd,ww)->{
                    try{a.put("seed",r.optInt("seed")).put("approval",r.optString("approval")).put("confirm",true);}catch(Exception err){return;}
                    act("guided-queue",a,out->{toast("Set ready. Review release in MyZeddy.");if(school)openOther();else refresh();});
                }).show();
            });
        }).show();
    }
    void helpPage(){
        headline("Zeddy101","From birth to lifelong learning. No outside assistant required.");
        btn(body,"Button guide",true,()->support("buttons.html#"+(school?"workshop":"myzeddy")));
        btn(body,"Install or update",false,()->support("downloads.html"));
        btn(body,"Questions and email support",false,()->support("faq.html"));
        btn(body,"Technical guide on GitHub",false,()->visit("https://github.com/Stratumnova/MyZeddy-/blob/main/docs/BUTTONS.md"));
        LinearLayout section=null;
        try(BufferedReader in=new BufferedReader(new InputStreamReader(getAssets().open("zeddy101.txt"),StandardCharsets.UTF_8))){
            String line;while((line=in.readLine())!=null){if(line.startsWith("# ")||line.trim().isEmpty())continue;
                if(line.startsWith("## ")){section=col(body,PANEL);text(section,line.substring(3),20,ACCENT,true);}
                else{if(section==null)section=col(body,PANEL);text(section,line,16,TEXT,false);}
            }
        }catch(IOException e){text(body,"Guide unavailable. Visit myzeddy.neocities.org/zeddy101.html.",16,ERROR,false);}
        btn(body,"Return to "+(school?"Workshop":"MyZeddy"),true,()->{helpOpen=false;render();});
        btn(body,"Open Zeddy101 website",false,()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://myzeddy.neocities.org/zeddy101.html")));}catch(Exception ex){toast("Visit myzeddy.neocities.org/zeddy101.html.");}});
    }
    void showSettingsReview(LinearLayout c){
        JSONObject review=status.optJSONObject("settings_review");
        text(c,"🕘 Recent settings changes",19,TEXT,true);
        if(review==null){text(c,"Refresh to read the engine's settings journal.",14,MUTED,false);return;}
        JSONArray changes=review.optJSONArray("recent_changes");
        if(changes==null||changes.length()==0)text(c,"No recorded settings changes yet. Your current settings are the birth defaults.",15,MUTED,false);
        else{for(int i=0;i<changes.length();i++){JSONObject r=changes.optJSONObject(i);if(r==null)continue;text(c,r.optString("name").replace('_',' ')+" · "+r.optString("old","—")+" → "+r.optString("new","—"),16,TEXT,true);text(c,r.optString("time","Time not recorded")+(r.has("at_save")?" · save "+r.optString("at_save"):""),13,MUTED,false);}}
        JSONObject current=review.optJSONObject("current");
        btn(c,"View current engine settings",false,()->{StringBuilder detail=new StringBuilder();if(current!=null){java.util.Iterator<String> keys=current.keys();while(keys.hasNext()){String k=keys.next();detail.append(k.replace('_',' ')).append(": ").append(current.optString(k,"—")).append("\n");}}new AlertDialog.Builder(this).setTitle("Current engine settings").setMessage(detail.toString()+"\nSTOP and space are engine controls, not mandatory mastery goals for Seed 0.").setPositiveButton("Close",null).show();});
        text(c,"Current run: "+(status.optBoolean("released")?"Released":"Not released")+" · stop at "+stat("stop_at")+" · pre-Sleep pause "+(status.optBoolean("presleep_pause")?"On":"Off"),14,MUTED,false);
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
        if(p.optBoolean("birth"))m+="Your selected Seed 0 lessons and sealed exam.";
        else if(!p.optBoolean("exam_passed"))m+="Previous exam did not pass. Continuing can weaken prior learning. Review the result before choosing.";
        JSONArray rr=p.optJSONArray("rows");StringBuilder reviewed=new StringBuilder(m+"\nExam: "+p.optString("exam")+"\n\n");for(int i=0;rr!=null&&i<rr.length();i++){JSONArray row=rr.optJSONArray(i);if(row!=null)reviewed.append(i+1).append(". ").append(row.optString(1)).append(" → ").append(row.optString(2)).append("\n");}
        new AlertDialog.Builder(this).setTitle("Release reviewed set?").setMessage(reviewed.toString()).setNegativeButton("Cancel",null).setPositiveButton("Release",(d,w)->{
            JSONObject a=obj("approval",p.optString("approval"));try{a.put("accept_failed_exam",!p.optBoolean("birth")&&!p.optBoolean("exam_passed"));}catch(Exception ignored){}
            act("release-execute",a,r->{toast("Set released. Training has not started.");refresh();});
        }).show();
    });}
    void authorizeOwner(Runnable next){
        if(school){openOther();return;}
        if(!status.optBoolean("manual_controls_available")){toast("Manual launch is not available in this build.");return;}
        new AlertDialog.Builder(this).setTitle("Authorize your local controls").setMessage("Allow this app to prepare, release and control your Zeddy for eight hours. Nothing starts automatically. You must separately confirm Start.").setNegativeButton("Cancel",null).setPositiveButton("Authorize",(d,w)->act("owner-authorize",obj("confirm",true),r->next.run())).show();
    }
    boolean hatched(){return status.optBoolean("hatched")||status.optBoolean("released")||!status.optBoolean("unborn",true);}
    void reviewBirth(){new AlertDialog.Builder(this).setTitle("Hatch Zeddy?").setMessage("Create your personal zero-weight Zeddy. No lessons are selected, released or trained by hatching. Your existing draft and queue stay unchanged.").setNegativeButton("Cancel",null).setPositiveButton("Hatch",(d,w)->act("hatch",obj("confirm",true),r->refresh())).show();}
    void reviewCurrent(){act("current-set",new JSONObject(),r->{JSONArray rs=r.optJSONArray("rows");StringBuilder msg=new StringBuilder(r.optString("exam")+"\n\n");for(int i=0;rs!=null&&i<rs.length();i++){JSONArray x=rs.optJSONArray(i);msg.append(i+1).append(". ").append(x.optString(1)).append(" → ").append(x.optString(2)).append("\n");}new AlertDialog.Builder(this).setTitle("Current set").setMessage(msg.toString()).setPositiveButton("Close",null).show();});}
    void petHome(){
        boolean born=hatched(), released=status.optBoolean("released"), running=status.optBoolean("running"), complete=status.optBoolean("run_complete"), pending=status.optBoolean("launch_pending")||status.optInt("unconfirmed")>0; String phase=status.optString("run_phase");
        headline(born?"Zeddy":"Meet your Zeddy","");
        LinearLayout c=col(body,PANEL);
        String look=!born?emoji("egg","🥚"):running?emoji("learning","📚"):!status.isNull("waiting_sleep")?emoji("sleep","💤"):emoji("hatched","🐣"); if(look.contains("|")){String[] pair=look.split("\\|",2);ImageView art=new ImageView(this);art.setImageBitmap(emojiBitmap(pair[0],pair[1]));art.setScaleType(ImageView.ScaleType.FIT_CENTER);c.addView(art,new LinearLayout.LayoutParams(-1,dp(140)));}else centered(c,look,92,ACCENT);
        centered(c,"Zeddy",26,TEXT);text(c,"Brain status",14,MUTED,true);centered(c,!born?"Waiting for birth":phase.equals("finalizing_exam")?"Finalizing sealed exam":running?"Learning · worker active":pending?"Launch pending · verify status":phase.equals("exam_recovery_required")?"Exam recovery required":!status.isNull("waiting_sleep")?"Waiting for Sleep":complete?"Set complete · review results":released?(status.isNull("saved")?"Ready to start":"Paused · ready to resume"):"Hatched · choose lessons",17,GREEN);
        centered(c,"Seed "+(status.isNull("seed")?"0":stat("seed")),14,MUTED);if(!born)text(c,"Born with zero learned weights. No pretrained brain, no tokenizer.",14,MUTED,false);
        LinearLayout numbers=row(c);metric(numbers,"Lessons",status.isNull("saved")?"0":stat("saved"));metric(numbers,"Pathways",stat("weights"));metric(numbers,"Sleeps",stat("sleeps"));
        if(!born){text(body,"Hatch, then choose First steps for an automatic set and exam. Training begins only after you confirm Start.",15,MUTED,false);btn(body,"🐣 Hatch Zeddy",true,()->reviewBirth());}
        if(released)btn(body,"📋 Review current set",false,()->reviewCurrent());
        if(running&&status.optBoolean("trainer_confirmed")&&!status.optBoolean("at_set_boundary"))btn(body,"🛑 Stop + save",false,()->control("stop",new JSONObject(),"Stops at the next committed 25-lesson save."));
        else if(released&&!running&&!pending&&!complete&&!phase.equals("exam_recovery_required")){
            if(!status.isNull("waiting_sleep"))btn(body,"💤 Review waiting Sleep",true,()->control("sleep",new JSONObject(),"Approves exactly this saved Sleep. Start separately to run it."));
            btn(body,status.isNull("saved")?"▶ Start training":"▶ Resume training",true,()->{if(!status.optBoolean("training_enabled"))authorizeOwner(()->control("start",new JSONObject(),"Start the released lessons only. Engine limits remain enabled."));else control("start",new JSONObject(),"Start the released lessons only. Engine limits remain enabled.");});
        }
        if(phase.equals("exam_recovery_required")&&!running&&!pending)btn(body,"Recover missing exam evidence",true,()->{Runnable review=()->transactionReview("exam-recovery-preview","exam-recover","Recover exam evidence","Evaluate the committed Sleep save only; no training or weight changes.");if(status.optBoolean("developer_enabled"))review.run();else authorizeOwner(review);});
        if(born&&complete)btn(body,"📊 Review exam results",true,()->act("xray-exam",new JSONObject(),r->new AlertDialog.Builder(this).setTitle("Sealed exam results").setMessage(r.optBoolean("available")?examText(r):r.optString("reason","Awaiting verified exam")).setPositiveButton("Close",null).show()));
        if(queued().length()>0){btn(body,"📋 Review next set in Workshop",false,()->openQueue());if(born&&!running&&!pending&&(!released||complete))btn(body,"Release next reviewed set",true,()->{if(status.optBoolean("release_enabled"))releaseNext();else authorizeOwner(this::releaseNext);});}
        else if(born&&(!released||complete)){if(rows().length()==0)btn(body,"Choose a learning path",true,this::guided);btn(body,"Open Workshop",false,this::openOther);}

        JSONObject sequence=status.optJSONObject("sequence");
        if(sequence!=null&&sequence.optBoolean("armed"))btn(body,"🛑 Hold next queued run",false,()->act("sequence-hold",new JSONObject(),r->refresh()));
        JSONObject last=status.optJSONObject("last_launch_result");
        if(status.optInt("unconfirmed")>0)text(body,running?"Worker active; process identity not confirmed. Wait for verified publication.":"Launch pending or interrupted. Refresh; if inactive, cancel it in Developer Options.",15,ACCENT,false);
        if(last!=null&&last.optString("status").equals("refused_or_stopped"))text(body,"Last run held: "+last.optString("reason"),14,MUTED,false);


        btn(body,"📤 Save run report",false,()->reportPicker());



    }
    void metric(LinearLayout r,String label,String v){LinearLayout c=new LinearLayout(this);c.setOrientation(LinearLayout.VERTICAL);c.setGravity(Gravity.CENTER);r.addView(c,new LinearLayout.LayoutParams(0,-2,1));centered(c,v,23,ACCENT);centered(c,label,12,MUTED);}
    void talk(){
        headline("Chat with Zeddy","Each question uses the latest save. History stays on this device.");
        android.content.SharedPreferences prefs=getSharedPreferences("local_chat",MODE_PRIVATE);
        JSONArray history;
        try{history=new JSONArray(prefs.getString("messages","[]"));}catch(JSONException e){history=new JSONArray();}
        final JSONArray log=history;
        if(log.length()>0)btn(body,"Clear chat",false,()->new AlertDialog.Builder(this).setTitle("Clear conversation?").setMessage("This removes the messages on this device. The brain stays unchanged.").setNegativeButton("Cancel",null).setPositiveButton("Clear",(d,w)->{prefs.edit().clear().apply();render();}).show());
        for(int i=0;i<log.length();i++){
            JSONObject m=log.optJSONObject(i);if(m==null)continue;
            LinearLayout c=col(body,PANEL);
            text(c,"You",13,ACCENT,true);text(c,m.optString("q"),17,TEXT,false).setTextIsSelectable(true);
            text(c,"Zeddy · save "+m.optInt("step"),13,GREEN,true);
            String answer=m.optString("answer");
            text(c,answer.isEmpty()?"(empty response)":answer,19,TEXT,true).setTextIsSelectable(true);
            text(c,m.optString("end")+"  ·  "+m.optString("hex"),13,MUTED,false).setTextIsSelectable(true);
        }
        if(status.optBoolean("unborn")){text(body,"Chat opens after the first committed save.",16,TEXT,true);return;}
        LinearLayout entry=col(body,PANEL2);
        EditText q=input(entry,"Ask Zeddy");q.setMaxLines(4);q.setBackground(bg(PANEL,12));
        btn(entry,"Send",true,()->{
            String prompt=q.getText().toString();
            if(prompt.isEmpty()){toast("Enter a question.");return;}
            act("talk",obj("question",prompt),r->{
                try{
                    JSONObject m=obj("q",prompt);
                    m.put("answer",r.optString("answer")).put("step",r.optInt("step")).put("hex",r.optString("hex"));
                    m.put("end",r.optBoolean("eos")?"Learned STOP":("action_budget".equals(r.optString("reason"))?"Action limit":"Character limit"));
                    log.put(m);while(log.length()>100)log.remove(0);
                    prefs.edit().putString("messages",log.toString()).apply();render();
                }catch(JSONException e){toast("Could not save chat.");}
            });
        });
        label(entry,"Last 100 exchanges · history is display only");
        scroll.post(()->scroll.fullScroll(View.FOCUS_DOWN));
    }
    void connections(int offset,int step){
        JSONObject args=obj("offset",offset);
        if(step>=0)try{args.put("step",step);}catch(JSONException e){return;}
        act("xray-connections",args,r->{
            LinearLayout content=new LinearLayout(this);content.setOrientation(LinearLayout.VERTICAL);
            content.setPadding(dp(16),dp(12),dp(16),dp(12));content.setBackgroundColor(BG);
            text(content,"IN / OUT count edges per byte. To and From show hidden hubs. Characters may share bytes.",14,MUTED,false);
            JSONArray rows=r.optJSONArray("entries");
            if(rows==null||rows.length()==0)text(content,"No connections at this save.",16,TEXT,false);
            for(int i=0;rows!=null&&i<rows.length();i++){
                String[] parts=rows.optString(i).split("\n",2);LinearLayout c=col(content,PANEL);
                text(c,parts[0],18,ACCENT,true);if(parts.length>1)text(c,parts[1],15,TEXT,false).setTextIsSelectable(true);
            }
            ScrollView view=new ScrollView(this);view.addView(content);
            AlertDialog.Builder d=new AlertDialog.Builder(this).setTitle("Pathways · save "+r.optInt("step")).setView(view).setNegativeButton("Close",null);
            if(offset>0)d.setNeutralButton("Previous",(x,y)->connections(offset-16,r.optInt("step")));
            if(!r.isNull("next_offset"))d.setPositiveButton("Next",(x,y)->connections(r.optInt("next_offset"),r.optInt("step")));
            d.show();
        });
    }
    void limits(JSONObject data){
        JSONObject v=data.optJSONObject("settings");
        LinearLayout f=new LinearLayout(this);f.setOrientation(LinearLayout.VERTICAL);f.setPadding(dp(18),dp(10),dp(18),dp(12));f.setBackgroundColor(BG);
        text(f,"Current limit "+data.optInt("limit")+" · longest target "+data.optInt("longest"),16,ACCENT,true);
        Spinner mode=new Spinner(this);
        String[] keys={"auto","manual","fixed"};
        mode.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Auto","Manual · next set","Fixed · until changed"}));
        f.addView(mode);
        String[] names={"minimum","extra","maximum","manual","fixed"};
        String[] titles={"Minimum","Extra characters","Maximum","Next set limit","Persistent limit"};
        LinearLayout[] fields=new LinearLayout[5];EditText[] numbers=new EditText[5];
        TextView help=text(f,"",15,TEXT,false);
        for(int i=0;i<5;i++){
            fields[i]=col(f,PANEL);label(fields[i],titles[i]);numbers[i]=input(fields[i],titles[i]);numbers[i].setInputType(2);numbers[i].setText(v.optString(names[i]));
        }
        mode.setOnItemSelectedListener(new AdapterView.OnItemSelectedListener(){
            public void onNothingSelected(AdapterView<?> parent){}
            public void onItemSelected(AdapterView<?> parent,View view,int n,long id){
                for(int i=0;i<5;i++)fields[i].setVisibility((n==0?i<3:i==n+2)?View.VISIBLE:View.GONE);
                help.setText(new String[]{"Longest curriculum answer plus extra, bounded by minimum and maximum.","Returns to Auto after a set finishes normally.","Uses the same limit across sets."}[n]);
            }});
        mode.setSelection(java.util.Arrays.asList(keys).indexOf(v.optString("mode")));
        text(f,"1–512 characters. Extra can be zero. Cutoffs never count as learned STOP.",14,MUTED,false);
        ScrollView sc=new ScrollView(this);sc.addView(f);
        AlertDialog dlg=new AlertDialog.Builder(this).setTitle("Answer cutoff").setView(sc).setNegativeButton("Cancel",null).setPositiveButton("Save",null).show();
        dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(view->{
            try{
                JSONObject a=obj("mode",keys[mode.getSelectedItemPosition()]);
                for(int i=0;i<5;i++)a.put(names[i],fields[i].getVisibility()==View.VISIBLE?Integer.parseInt(numbers[i].getText().toString()):v.getInt(names[i]));
                act("limits-set",a,r->{dlg.dismiss();toast("Answer limit: "+r.optInt("limit"));render();});
            }catch(Exception e){toast("Check the character counts.");}
        });
    }
    void basicGenerator(){
        int available=100-rows().length();if(available<1){toast("Set is full.");return;}
        LinearLayout f=new LinearLayout(this);f.setOrientation(LinearLayout.VERTICAL);f.setPadding(dp(18),dp(12),dp(18),dp(12));f.setBackgroundColor(BG);
        Spinner topic=new Spinner(this);topic.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Number words → digits","Addition and subtraction","Copy one letter","Mixed basics"}));f.addView(topic);
        text(f,"Examples    seven → 7     3 + 2 = → 5     Copy b → b",15,TEXT,false);
        label(f,"How many? 1–"+available);EditText count=input(f,"Questions");count.setInputType(2);count.setText(""+Math.min(25,available));
        new AlertDialog.Builder(this).setTitle("Generate basic questions").setView(f).setNeutralButton("Byte drills",(d,w)->generator()).setNegativeButton("Cancel",null).setPositiveButton("Preview",(d,w)->{
            try{
                int n=Integer.parseInt(count.getText().toString());if(n<1||n>available)throw new IllegalArgumentException();
                JSONObject args=obj("count",n);args.put("subject",new String[]{"digits","math","letters","mix"}[topic.getSelectedItemPosition()]);args.put("seed",new java.util.Random().nextInt(Integer.MAX_VALUE));
                act("basic-preview",args,r->appendImport(r.optString("markdown")));
            }catch(Exception e){toast("Enter 1–"+available+" questions.");}
        }).show();
    }
    void brain(){headline("Inside the brain","Measured development, not pretend milestones.");LinearLayout c=col(body,PANEL);centered(c,"🧠",64,TEXT);
        if(status.optBoolean("unborn"))text(c,"No learned pathways yet.",16,MUTED,false);else {btn(c,"View pathways",true,()->connections(0,-1));btn(c,"Raw edge weights",false,()->brainPage(0));}
        btn(body,"🔬 Export Observatory scan ZIP",true,()->scanReview());btn(body,"🌐 Open Zeddy Observatory",false,()->openObservatory());
    }
    void brainPage(int offset){act("brain",obj("offset",offset),r->{StringBuilder b=new StringBuilder("Save "+r.optInt("step")+" · "+r.optInt("weights")+" pathways\n"+r.optString("families")+"\n\n");JSONArray a=r.optJSONArray("pathways");for(int i=0;a!=null&&i<a.length();i++){JSONObject x=a.optJSONObject(i);b.append(x.optString("key")).append("  ").append(x.optString("weight")).append("\n");}AlertDialog.Builder d=new AlertDialog.Builder(this).setTitle("Pathway map").setMessage(b.toString()).setNegativeButton("Close",null);if(!r.isNull("next_offset"))d.setPositiveButton("Next 100",(x,y)->brainPage(r.optInt("next_offset")));d.show();});}
    void schoolHome(){headline("Zeddy's school","One set at a time, then we review.");
        if(!hatched())btn(body,"Open MyZeddy to hatch",true,this::openOther);
        else if(rows().length()==0&&queued().length()==0)btn(body,"Choose a learning path",true,this::guided);
        LinearLayout c=col(body,PANEL);text(c,"📚  "+draft.optString("title","My next set"),22,TEXT,true);int n=rows().length();text(c,n+" / 100 lessons drafted",18,ACCENT,true);
        ProgressBar bar=new ProgressBar(this,null,android.R.attr.progressBarStyleHorizontal);bar.setMax(100);bar.setProgress(n);bar.setProgressTintList(android.content.res.ColorStateList.valueOf(ACCENT));c.addView(bar,new LinearLayout.LayoutParams(-1,dp(12)));
        for(int i=0;i<4;i++)text(c,(n>=(i+1)*25?"✅":"📖")+" Packet "+(i+1)+"   "+Math.max(0,Math.min(25,n-i*25))+" / 25",15,MUTED,false);
        if(n>0)btn(c,"Review lessons",true,()->gotoTab(2));
        btn(body,"🐣  Load optional starter character set",false,()->new AlertDialog.Builder(this).setTitle("Load optional starter draft?").setMessage("Replaces the current draft only. The engine will not release or train it.").setNegativeButton("Cancel",null).setPositiveButton("Load",(d,w)->act("draft-first",obj("replace",true),this::update)).show());

        btn(body,"🎲  Generate checked questions",false,()->basicGenerator());
        btn(body,"📥  Import Markdown lesson pack",false,()->importPack());
        btn(body,"Make files with GPT",false,this::packHelp);
        if(n==0)btn(body,"Restore archived draft",false,this::restoreDraft);
        if(n>0)btn(body,"📤  Export draft as Markdown",false,()->act("draft-export",new JSONObject(),this::saveDocument));

        btn(body,"📋 Sealed exams",false,()->{examOpen=true;render();});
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
        LinearLayout selection=row(c);for(int i=0;i<4;i++){final int p=i;TextView v=new TextView(this);v.setText("Packet "+(i+1));v.setGravity(Gravity.CENTER);v.setTextSize(13);v.setTextColor(packet==i?ACCENT:MUTED);v.setPadding(0,dp(12),0,dp(12));selection.addView(v,new LinearLayout.LayoutParams(0,-2,1));v.setOnClickListener(w->navigate(tab,p));}
        if(r.length()<=packet*25)text(c,"No lessons in this packet yet.",16,MUTED,false);
        for(int i=packet*25;i<Math.min(r.length(),(packet+1)*25);i++){final int index=i;JSONArray a=r.optJSONArray(i);if(a==null)continue;LinearLayout line=row(c);TextView v=new TextView(this);v.setText((i+1)+".  "+a.optString(1)+"  →  "+a.optString(2));v.setTextColor(TEXT);v.setTextSize(18);v.setPadding(0,dp(10),0,dp(10));v.setOnClickListener(w->editLesson(index));line.addView(v,new LinearLayout.LayoutParams(0,-2,1));TextView del=new TextView(this);del.setText("✕");del.setTextSize(18);del.setTextColor(MUTED);del.setGravity(Gravity.CENTER);line.addView(del,new LinearLayout.LayoutParams(dp(42),dp(48)));del.setContentDescription("Delete lesson "+(i+1));del.setOnClickListener(w->new AlertDialog.Builder(this).setTitle("Delete this draft lesson?").setNegativeButton("Cancel",null).setPositiveButton("Delete",(d,b)->act("draft-delete",obj("index",index),this::update)).show());}
        if(r.length()>0){
            text(body,"Tap a lesson to edit it. Use × to delete one.",14,MUTED,false);
            if(packet*25<r.length())btn(body,"Delete packet "+(packet+1)+" · "+Math.min(25,r.length()-packet*25)+" lessons",false,()->{
                JSONObject a=draftArgs("packet");
                try{a.put("index",packet);}catch(Exception e){return;}
                changeDraft(a,"Delete packet "+(packet+1)+"?");
            });
            btn(body,"Archive and clear draft",false,()->changeDraft(draftArgs("archive"),"Archive and clear?"));
            btn(body,"Clear entire draft · "+r.length(),false,()->changeDraft(draftArgs("clear"),"Delete all draft lessons?"));
        }
        btn(body,"📤  Export lesson pack",false,()->act("draft-export",new JSONObject(),this::saveDocument));
        btn(body,"🗂️  Add complete set to queue",true,()->act("queue-preview",new JSONObject(),checked->previewDialog("Queue checked set",checked,()->act("queue-add",obj("approved_sha256",checked.optString("sha256")),d->{draft=d;gotoTab(3);}))));
        btn(body,"✅  Validate draft",true,()->act("draft-check",new JSONObject(),d->new AlertDialog.Builder(this).setTitle("Draft validation passed").setMessage(d.optInt("count")+" lessons · "+d.optInt("complete_packets")+" complete packets\n"+d.optInt("exams_checked")+" sealed exams checked without revealing content.\n"+(d.optBoolean("complete_set")?"Complete 100-lesson draft.":"Complete the set before release.")).setPositiveButton("OK",null).show()));
        LinearLayout hold=col(body,PANEL);text(hold,"🔒 Owner approval required",19,ACCENT,true);text(hold,status.optString("hold_reason"),14,MUTED,false);
    }
    void chooseWorkspace(){if(school){toast("Choose the folder in MyZeddy settings.");openOther();return;}documentPending=true;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT_TREE);i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION|Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION);try{startActivityForResult(i,PICK_WORKSPACE);}catch(Exception e){documentPending=false;toast("Folder picker unavailable.");}}
    void settings(){headline("Settings","Shared by MyZeddy and Workshop.");LinearLayout c=col(body,PANEL);
        text(c,"🐣  Model: "+status.optString("run"),18,TEXT,true);text(c,"Model seed 0 · "+(pair.endsWith(".standalone")?"Owner Edition":"GitHub Edition")+"",14,MUTED,false);
        if(!school){if(!status.optBoolean("running"))btn(c,"Answer cutoff",false,()->act("limits-get",new JSONObject(),this::limits));else label(c,"Answer cutoff is available between runs.");}showSettingsReview(c);btn(c,"📖 Zeddy101 help",false,()->openHelp());
        LinearLayout hw=col(body,PANEL);text(hw,"📱 Hardware guards",19,TEXT,true);text(hw,"Optional device-local limits. All custom guards are off by default; Android manages device resources.",14,MUTED,false);btn(hw,school?"View hardware guards":"Review or adjust hardware guards",false,()->act("hardware-get",new JSONObject(),this::hardwareDialog));

        if(!status.optBoolean("running")&&status.optInt("unconfirmed")==0){LinearLayout look=col(body,PANEL);text(look,"Personalize Zeddy",19,TEXT,true);text(look,"Choose Zeddy’s appearance and menu icons whenever training is idle. These are cosmetic only.",14,MUTED,false);btn(look,school?"Personalize in MyZeddy":"Choose emojis",false,()->{if(school)openOther();else personalize();});}
        btn(body,"🧩 Emoji kitchen",false,()->emojiKitchen());
        LinearLayout storage=col(body,PANEL);text(storage,"📁 Shared folder",19,TEXT,true);text(storage,"Select or create Documents/MyZeddy in MyZeddy. Both apps export here; live weights stay private.",14,MUTED,false);btn(storage,"Choose shared folder",false,()->chooseWorkspace());
        if(!school){
            btn(storage,"Create private backup",false,()->act("backup-create",new JSONObject(),this::saveBackup));
            btn(storage,"Restore reviewed backup",false,()->{documentPending=true;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");try{startActivityForResult(i,PICK_BACKUP);}catch(Exception e){documentPending=false;toast("Backup picker unavailable.");}});
        }else btn(storage,"Back up or restore in MyZeddy",false,()->openOther());
        if(!school){
            btn(storage,"Check foreground service (no training)",false,()->act("service-check-start",new JSONObject(),r->toast("Service diagnostic started. Check its result below.")));
            btn(storage,"Service diagnostic result",false,()->act("service-check-status",new JSONObject(),r->new AlertDialog.Builder(this).setTitle("Foreground service check").setMessage(r.toString()).setPositiveButton("Close",null).show()));
        }
        btn(storage,"Check embedded runtime",false,()->act("runtime-selfcheck",new JSONObject(),r->new AlertDialog.Builder(this).setTitle("Runtime diagnostics").setMessage(r.toString()).setPositiveButton("Close",null).show()));
        LinearLayout ai=col(body,PANEL);text(ai,"🤖 Assistant connection",19,TEXT,true);text(ai,"Optional. Use a local paired assistant or export Markdown without connecting anything.",15,MUTED,false);
        if(!school){
            btn(ai,"Connect local assistant (15 min)",false,()->new AlertDialog.Builder(this).setTitle("Enable optional assistant access?").setMessage("Localhost only. A temporary token permits read-only X-rays and suggestions. Nothing can train or change the brain without your local confirmation.").setNegativeButton("Cancel",null).setPositiveButton("Connect",(x,y)->act("assistant-start",new JSONObject(),this::assistantCredentials)).show());
            btn(ai,"Connection status",false,()->act("assistant-status",new JSONObject(),r->new AlertDialog.Builder(this).setTitle("Assistant connection").setMessage(r.toString()).setPositiveButton("Close",null).show()));
            btn(ai,"Disconnect assistant",false,()->act("assistant-stop",new JSONObject(),r->toast("Assistant disconnected.")));
            btn(ai,"Review assistant suggestion",false,()->act("assistant-proposal",new JSONObject(),r->{JSONObject p=r.optJSONObject("proposal");if(p==null){toast("No pending suggestion.");return;}reviewSuggestion(p);}));
            btn(ai,"Discard assistant suggestion",false,()->act("assistant-clear",new JSONObject(),r->toast("Suggestion discarded.")));
        }else btn(ai,"Manage connection in MyZeddy",false,()->openOther());
        btn(ai,"Export X-ray",false,()->xrayPicker());
        LinearLayout d=col(body,PANEL);Switch sw=new Switch(this);sw.setText("🛠️ Developer Options");sw.setTextColor(TEXT);sw.setTextSize(17);sw.setChecked(draft.optBoolean("developer"));d.addView(sw);sw.setOnCheckedChangeListener((b,v)->act("developer",obj("enabled",v),this::update));
        if(draft.optBoolean("developer")){text(d,"Developer laboratory",18,ACCENT,true);text(d,"Engine status: "+(status.optBoolean("running")?"Running":"Stopped")+"\nStop limit: "+stat("stop_at")+"\nWaiting Sleep: "+stat("waiting_sleep")+"\nShare mode: "+stat("share_mode"),15,MUTED,false);btn(d,"Refresh diagnostics",false,()->refresh());
        if(!school)btn(d,"⚠️ Wipe MyZeddy",false,()->wipeReview()).setTextColor(ERROR);
        else btn(d,"Wipe MyZeddy (open app)",false,()->openOther());
        btn(d,"Review owner authorization",false,()->{if(school)openOther();else authorizeOwner(this::refresh);});
        btn(d,"Cancel an interrupted launch request",false,()->new AlertDialog.Builder(this).setTitle("Cancel pending launch?").setMessage("Only an inactive request is cancelled; committed saves are not changed.").setNegativeButton("Cancel",null).setPositiveButton("Confirm",(x,y)->act("cancel-launch",obj("confirm",true),r->refresh())).show());
        btn(d,"Review rollback",false,()->rollbackReview());
        btn(d,"Check interrupted rollback",false,()->transactionReview("rollback-recovery-preview","rollback-recover","Recover interrupted rollback","Restore only the verified transaction; no training starts."));
        btn(d,"Review sealed exam recovery",false,()->transactionReview("exam-recovery-preview","exam-recover","Recover exam evidence","Only committed Sleep saves are evaluated; protected questions remain private. No learning."));
        if(status.optBoolean("released")){for(String key:new String[]{"stop_share","space_share"})btn(d,"Adjust "+key,false,()->{EditText v=new EditText(this);v.setInputType(8194);new AlertDialog.Builder(this).setTitle(key+" (engine caps apply)").setView(v).setNegativeButton("Cancel",null).setPositiveButton("Review",(x,y)->{try{JSONObject a=obj("name",key);a.put("value",Double.parseDouble(v.getText().toString()));control("set",a,"Change this share at the committed pause. The engine checks the cap.");}catch(Exception e){toast("Enter a valid number.");}}).show();});}
        if(status.optBoolean("released")){btn(d,"Pre-Sleep pause "+(status.optBoolean("presleep_pause")?"off":"on"),false,()->control("presleep",obj("enabled",!status.optBoolean("presleep_pause")),"Stops before consolidation for review."));if(status.optBoolean("running"))btn(d,"Stop now",false,()->control("stop-now",new JSONObject(),"Uncommitted lessons will replay on resume."));if(status.optBoolean("stop_waiting"))btn(d,"Clear stop request",false,()->control("clear-stop",new JSONObject(),"Archive the stale stop request."));if(status.optBoolean("growth_pause"))for(int n:new int[]{50,200,500})btn(d,"Allow +"+n+" growth",false,()->control("growth",obj("amount",n),"Approve precisely this waiting growth allowance."));
            btn(d,"Set stop checkpoint",false,()->numericControl("stop-at","step","Stop at a multiple of 25, not below the current save."));
            for(String k:new String[]{"reward_step_pct","steep_hit_points","steep_hit_cap_per_set"})btn(d,"Adjust "+k,false,()->numericControl("set",k,"Only values allowed by engine policy are accepted."));
            btn(d,"Review use-rule pruning",false,()->control("prune",new JSONObject(),"Orders checked use-rule pruning at the committed save on next start. This can change pathways; newborn/frozen protection and retention checks remain."));
            for(String method:new String[]{"add","remove"})btn(d,"Watch pathway: "+method,false,()->{EditText v=new EditText(this);v.setHint("d:65:65");new AlertDialog.Builder(this).setTitle("Pathway watch").setView(v).setNegativeButton("Cancel",null).setPositiveButton("Review",(x,y)->{JSONObject a=obj("method",method);try{a.put("key",v.getText().toString());}catch(Exception ignored){}control("watch",a,"Change the watch list only at a committed pause.");}).show();});
        }}
        LinearLayout about=col(body,PANEL);text(about,"About MyZeddy",19,TEXT,true);text(about,"Version 0.3.1 · "+(pair.endsWith("community")?"GitHub":"Owner")+" edition",14,MUTED,false);text(about,"Zeddybase · Coming soon",16,ACCENT,true);text(about,"A future edition with trained foundational abilities. Not included in this release.",14,MUTED,false);btn(about,"Check for updates",false,()->{try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://myzeddy.neocities.org/downloads.html")));}catch(Exception ex){toast("Visit myzeddy.neocities.org/downloads.html.");}});btn(body,"Third-party notices",false,()->notices());
        btn(body,"📤  Save pre/during/post report",false,()->reportPicker());
        btn(body,school?"🏠 Open MyZeddy":"📚 Open Workshop",false,()->openOther());
    }
    void hardwareDialog(JSONObject data){
        JSONObject cfg=data.optJSONObject("settings"), readings=data.optJSONObject("readings"), last=data.optJSONObject("guard_status");
        if(cfg==null){toast("No hardware settings available.");return;}
        LinearLayout panel=new LinearLayout(this);panel.setOrientation(LinearLayout.VERTICAL);panel.setPadding(dp(18),dp(8),dp(18),dp(12));
        ScrollView scroll=new ScrollView(this);scroll.addView(panel);
        text(panel,"Android's native protections are always active. These optional limits apply only to Zeddy; they do not change system settings or model weights.",15,TEXT,false);
        if(readings!=null){String[] rk={"thermal_level","battery_pct","battery_c","ram_mib","storage_mib","available_processors"};String[] rl={"Thermal level","Battery %","Battery °C","Available RAM MiB","Free storage MiB","Available processors"};StringBuilder b=new StringBuilder();for(int i=0;i<rk.length;i++)b.append(rl[i]).append(": ").append(readings.isNull(rk[i])?"Unavailable":readings.optString(rk[i],"Unavailable")).append("\n");text(panel,b.toString(),14,MUTED,false);}
        if(last!=null)text(panel,"Last guard status: "+last.optString("state")+" — "+last.optString("reason"),14,TEXT,false);
        String[] flags={"thermal_enabled","battery_enabled","battery_temp_enabled","ram_enabled","storage_enabled","cpu_enabled","auto_resume"};
        String[] labels={"Android thermal limit","Battery percentage cutoff","Battery temperature cutoff","Minimum available RAM","Minimum free storage","Limit eligible logical CPU cores","Resume after stable cooldown"};
        String[] values={"thermal_level","battery_min_pct","battery_max_c","ram_min_mib","storage_min_mib","cpu_cores","cooldown_seconds","max_wait_minutes"};
        String[] hints={"Thermal status (1–3)","Battery minimum (%)","Battery maximum (°C)","Available RAM minimum (MiB)","Private storage minimum (MiB)","Eligible CPU core count","Stable cooldown (seconds)","Maximum cooldown wait (minutes)"};
        java.util.Map<String,Switch> toggles=new java.util.LinkedHashMap<>();java.util.Map<String,EditText> fields=new java.util.LinkedHashMap<>();
        boolean editable=!school&&!status.optBoolean("running")&&status.optInt("unconfirmed")==0;
        for(int i=0;i<flags.length;i++){
            Switch sw=new Switch(this);sw.setText(labels[i]);sw.setTextColor(TEXT);sw.setChecked(cfg.optBoolean(flags[i]));sw.setEnabled(editable);panel.addView(sw);toggles.put(flags[i],sw);
            final int start=i, end=i==6?8:i+1;
            for(int k=start;k<end;k++){text(panel,hints[k],13,MUTED,false);EditText field=new EditText(this);field.setTextColor(TEXT);field.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);field.setText(String.valueOf(cfg.optInt(values[k])));field.setEnabled(editable&&sw.isChecked());panel.addView(field);fields.put(values[k],field);}
            sw.setOnCheckedChangeListener((button,on)->{for(int k=start;k<end;k++)fields.get(values[k]).setEnabled(editable&&on);});
        }
        text(panel,"Cooldown resume only applies to an already running, authorized foreground session; no automatic birth, launch, reboot resume or restart after an owner stop. Changes require a stopped engine. Limits stay on this device, not in brain backups.",14,MUTED,false);
        AlertDialog.Builder builder=new AlertDialog.Builder(this).setTitle("Hardware guards").setView(scroll).setNegativeButton("Close",null);
        if(!editable){if(school)builder.setNeutralButton("Open MyZeddy",(d,w)->openOther());builder.show();return;}
        AlertDialog dialog=builder.setPositiveButton("Save settings",null).create();dialog.show();
        dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v->{
            JSONObject next=new JSONObject();
            try{for(String k:flags)next.put(k,toggles.get(k).isChecked());for(String k:values)next.put(k,Integer.parseInt(fields.get(k).getText().toString().trim()));}
            catch(Exception e){toast("Enter valid whole-number settings.");return;}
            JSONObject args=obj("settings",next);try{args.put("revision",data.getString("revision")).put("confirm",true);}catch(Exception e){toast("Reopen hardware settings.");return;}
            Runnable save=()->act("hardware-set",args,result->{dialog.dismiss();toast("Device-local hardware settings saved. No training started.");refresh();});
            if(next.optBoolean("auto_resume"))new AlertDialog.Builder(this).setTitle("Allow cooldown resume?").setMessage("Only a resource pause during your current authorized run may resume automatically. Owner stop, missing sensor, expired authorization and maximum wait still stop the run.").setNegativeButton("Cancel",null).setPositiveButton("Confirm", (d,w)->save.run()).show();else save.run();
        });
    }
    void notices(){
        try{String[] all=getAssets().list("");java.util.ArrayList<String> names=new java.util.ArrayList<>();for(String n:all)if(n.endsWith(".txt")&&(n.contains("LICENSE")||n.contains("NOTICE")||n.contains("MPL")))names.add(n);java.util.Collections.sort(names);String[] a=names.toArray(new String[0]);new AlertDialog.Builder(this).setTitle("Third-party notices").setItems(a,(d,w)->{try(InputStream in=getAssets().open(a[w])){ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=in.read(buf))!=-1)b.write(buf,0,n);new AlertDialog.Builder(this).setTitle(a[w]).setMessage(b.toString("UTF-8")).setPositiveButton("Close",null).show();}catch(Exception e){toast("Notice unavailable.");}}).setNegativeButton("Close",null).show();}catch(Exception e){toast(e.getMessage());}
    }
    void reviewSuggestion(JSONObject suggestion){
        String op=suggestion.optString("action");JSONObject a=suggestion.optJSONObject("arguments");if(a==null)a=new JSONObject();final JSONObject args=a;
        switch(op){
            case "release":releaseNext();return;
            case "rollback-recover":transactionReview("rollback-recovery-preview","rollback-recover","Recover interrupted rollback","Recover only verified state; no training starts.");return;
            case "exam-recover":transactionReview("exam-recovery-preview","exam-recover","Recover sealed exam evidence","Aggregate evidence only. No learning.");return;
            case "rollback-apply":act("rollback-preview",args,v->{JSONObject plan=v.optJSONObject("plan");JSONArray moves=plan==null?null:plan.optJSONArray("moves");AlertDialog.Builder b=new AlertDialog.Builder(this).setTitle("Assistant suggested rollback").setMessage("Return to save "+args.optInt("step")+"; archive "+(moves==null?0:moves.length())+" later files. No automatic restart.").setNegativeButton("Close",null);if(v.optBoolean("apply_enabled"))b.setPositiveButton("Archive and roll back",(x,y)->{try{args.put("approval",v.optString("digest"));args.put("confirm",true);}catch(Exception ignored){}act("rollback-apply",args,z->refresh());});b.show();});return;
            case "sequence-arm":act("sequence-preview",new JSONObject(),v->{AlertDialog.Builder b=new AlertDialog.Builder(this).setTitle("Assistant suggested automatic sequence").setMessage(v.optString("explanation")+"\n"+v.optJSONObject("plan")).setNegativeButton("Close",null);if(v.optBoolean("authorized"))b.setPositiveButton("Arm reviewed sequence",(x,y)->act("sequence-arm",obj("approval",v.optString("approval")),z->refresh()));b.show();});return;
            case "draft-import":case "draft-generate":case "queue-add":
                String preview=op.equals("draft-import")?"import-check":op.equals("draft-generate")?"generate-check":"queue-preview";
                act(preview,args,v->previewDialog(op.equals("queue-add")?"Queue assistant-reviewed set":"Assistant-proposed lessons",v,()->{try{args.put("approved_sha256",v.optString("sha256"));}catch(Exception ignored){}act(op,args,z->refresh());}));return;
            case "draft-first":case "draft-add":case "draft-delete":case "queue-assign-exam":case "queue-move":case "queue-remove":case "queue-mode":case "queue-hold":case "sequence-hold":case "cancel-launch":
                new AlertDialog.Builder(this).setTitle("Review assistant suggestion").setMessage(op+"\n"+args.toString()+"\nThis changes only the explicitly selected local control or draft. A sequence may be held; no training starts.").setNegativeButton("Cancel",null).setPositiveButton("Confirm",(x,y)->{try{args.put("confirm",true);if(op.equals("draft-first"))args.put("replace",true);}catch(Exception ignored){}act(op,args,z->refresh());}).show();return;
            default:control(op,args,"Assistant suggested: "+op+"\n"+args.toString()+"\nReview carefully. Only your confirmation can apply a valid action.");
        }
    }
    interface EmojiChoice {void pick(String value);}
    void pickEmoji(String title,EmojiChoice callback){
        java.util.ArrayList<String[]> entries=new java.util.ArrayList<>();
        try(java.io.BufferedReader reader=new java.io.BufferedReader(new java.io.InputStreamReader(getAssets().open("emoji-catalog.tsv"),java.nio.charset.StandardCharsets.UTF_8))){String line;while((line=reader.readLine())!=null){String[] item=line.split("\t",3);if(item.length==3)entries.add(item);}}catch(Exception ex){toast("Emoji catalog unavailable.");return;}
        LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);form.setPadding(dp(12),dp(6),dp(12),dp(6)); EditText search=input(form,"Search all emoji by name, group or glyph");ListView list=new ListView(this);form.addView(list,new LinearLayout.LayoutParams(-1,dp(360)));android.widget.ArrayAdapter<String> adapter=new android.widget.ArrayAdapter<>(this,android.R.layout.simple_list_item_1,new java.util.ArrayList<String>());list.setAdapter(adapter);
        java.util.ArrayList<String[]> matches=new java.util.ArrayList<>();Runnable filter=()->{String q=search.getText().toString().toLowerCase(java.util.Locale.ROOT);matches.clear();adapter.clear();for(String[] item:entries){if((item[0]+" "+item[1]+" "+item[2]).toLowerCase(java.util.Locale.ROOT).contains(q)){matches.add(item);adapter.add(item[0]+"  "+item[1]);}}adapter.notifyDataSetChanged();};filter.run();
        AlertDialog dialog=new AlertDialog.Builder(this).setTitle(title+" · "+entries.size()+" emoji").setView(form).setNegativeButton("Cancel",null).create();list.setOnItemClickListener((parent,view,position,id)->{String value=matches.get(position)[0];dialog.dismiss();callback.pick(value);});search.addTextChangedListener(new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){filter.run();}public void afterTextChanged(android.text.Editable e){}});dialog.show();
    }
    void personalize(){
        act("appearance-get",new JSONObject(),v->{
            String[] keys={"egg","hatched","learning","sleep","home","talk","brain","settings","school","lessons","review","queue","workshop_settings"};
            String[] labels={"Before birth","Hatched Zeddy","Learning","Sleep","MyZeddy: Home","MyZeddy: Chat","MyZeddy: Brain","MyZeddy: Settings","Workshop: School","Workshop: Lessons","Workshop: Review","Workshop: Queue","Workshop: Settings"};
            String[] choices={"🥚","🐣","🐥","🐉","🦊","🐱","🐶","🤖","👾","🦉","🦋","🦄","🐙","🌱","🌟","⚡","🔥","💎","🌙","💤","📚","🏠","💬","🧠","⚙️","🏫","✏️","📋","🗂️","🧪","🔬","🛠️","🎯","💡","🧩","❤️","🚀","🎨","🌈","🛸"};
            ScrollView sc=new ScrollView(this);LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);form.setPadding(dp(16),dp(8),dp(16),dp(8));sc.addView(form);
            EditText[] editors=new EditText[keys.length];
            for(int i=0;i<keys.length;i++){final int j=i;label(form,labels[i]);LinearLayout rr=row(form);EditText e=new EditText(this);e.setSingleLine(true);e.setText(v.optString(keys[i]));e.setTextColor(TEXT);e.setTextSize(25);e.setContentDescription(labels[i]);rr.addView(e,new LinearLayout.LayoutParams(0,dp(55),1));editors[i]=e;Button choose=new Button(this);choose.setText("Choose");choose.setAllCaps(false);rr.addView(choose,new LinearLayout.LayoutParams(dp(104),dp(55)));choose.setOnClickListener(w->pickEmoji(labels[j],picked->{if(j<4)new AlertDialog.Builder(this).setTitle("Zeddy appearance").setItems(new String[]{"Single emoji","Combine with another emoji"},(dd,kk)->{if(kk==0)editors[j].setText(picked);else pickEmoji("Second emoji",second->editors[j].setText(picked+"|"+second));}).show();else editors[j].setText(picked);}));}
            new AlertDialog.Builder(this).setTitle("Personalize Zeddy").setView(sc).setNegativeButton("Cancel",null).setPositiveButton("Save",(d,w)->{JSONObject a=new JSONObject();try{for(int i=0;i<keys.length;i++)a.put(keys[i],editors[i].getText().toString());act("appearance-set",a,r->refresh());}catch(Exception e){toast(e.getMessage());}}).show();
        });
    }
    void wipeReview(){
        act("wipe-preview",new JSONObject(),p->{
            LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);form.setPadding(dp(20),dp(12),dp(20),dp(8));
            text(form,"Permanently clear Zeddy’s private brain, all checkpoints and internal archives, lesson drafts and queues, settings, personalization, local backups and assistant permissions. Both apps will return to a fresh Seed 0 birth. MyZeddy will close.",16,TEXT,false);
            text(form,"Files you exported, your selected shared folders, and backups saved outside the apps will NOT be deleted. Archive anything you want to keep yourself before wiping.",15,ACCENT,false);
            text(form,"Type WIPE MYZEDDY to confirm. This cannot be undone without an external backup.",15,ERROR,true);
            EditText phrase=new EditText(this);phrase.setSingleLine(true);phrase.setHint("WIPE MYZEDDY");form.addView(phrase);
            AlertDialog dialog=new AlertDialog.Builder(this).setTitle("Wipe MyZeddy permanently?").setView(form).setNegativeButton("Cancel",null).setPositiveButton("Wipe private data",null).create();
            dialog.setOnShowListener(x->dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(b->{if(!"WIPE MYZEDDY".equals(phrase.getText().toString())){phrase.setError("Type WIPE MYZEDDY exactly");return;}JSONObject a=obj("approval",p.optString("approval"));try{a.put("phrase",phrase.getText().toString());a.put("confirm",true);}catch(Exception ignored){}dialog.dismiss();act("wipe-confirm",a,r->finishAndRemoveTask());}));dialog.show();
        });
    }
    void rollbackReview(){
        act("rollback-list",new JSONObject(),r->{
            JSONArray saves=r.optJSONArray("saves");
            java.util.ArrayList<Integer> candidates=new java.util.ArrayList<>();
            if(saves!=null)for(int i=0;i<saves.length();i++){JSONObject v=saves.optJSONObject(i);if(v!=null&&v.optBoolean("candidate"))candidates.add(v.optInt("step"));}
            if(candidates.isEmpty()){toast("No earlier committed checkpoint.");return;}
            String[] labels=new String[candidates.size()];for(int i=0;i<labels.length;i++)labels[i]="Save "+candidates.get(i);
            new AlertDialog.Builder(this).setTitle("Choose earlier checkpoint").setItems(labels,(x,y)->{
                int step=candidates.get(y);act("rollback-preview",obj("step",step),v->{
                    JSONObject plan=v.optJSONObject("plan");JSONArray moves=plan==null?null:plan.optJSONArray("moves");
                    String message="Return to save "+step+". Archive "+(moves==null?0:moves.length())+" later files; earlier saves stay unchanged. No automatic restart.\n\nReview digest: "+v.optString("digest");
                    AlertDialog.Builder b=new AlertDialog.Builder(this).setTitle("Review rollback").setMessage(message+(v.optBoolean("apply_enabled")?"":"\n\nRollback is not available for this checkpoint.")).setNegativeButton("Close",null);
                    if(v.optBoolean("apply_enabled"))b.setPositiveButton("Archive and roll back",(u,w)->{JSONObject a=obj("step",step);try{a.put("approval",v.optString("digest"));a.put("confirm",true);}catch(Exception ignored){}act("rollback-apply",a,z->refresh());});
                    b.show();
                });
            }).show();
        });
    }
    void transactionReview(String preview,String apply,String title,String description){
        act(preview,new JSONObject(),v->{
            AlertDialog.Builder b=new AlertDialog.Builder(this).setTitle(title).setMessage(description+"\n\n"+v.optJSONObject("review").toString()+(v.optBoolean("authorized")?"":"\n\nNo eligible recovery or owner authorization.")).setNegativeButton("Close",null);
            if(v.optBoolean("authorized"))b.setPositiveButton("Confirm recovery",(x,y)->{JSONObject a=obj("approval",v.optString("approval"));try{a.put("confirm",true);}catch(Exception ignored){}act(apply,a,z->refresh());});
            b.show();
        });
    }
    void numericControl(String action,String name,String description){
        EditText v=new EditText(this);v.setInputType(2);new AlertDialog.Builder(this).setTitle(name).setMessage(description).setView(v).setNegativeButton("Cancel",null).setPositiveButton("Review",(x,y)->{try{int n=Integer.parseInt(v.getText().toString());JSONObject a=action.equals("set")?obj("name",name):obj("step",n);if(action.equals("set"))a.put("value",n);control(action,a,description);}catch(Exception e){toast("Enter a whole number.");}}).show();
    }
    void assistantCredentials(JSONObject r){
        String msg=r.optString("url")+"\nBearer token (private; expires in 15 min):\n"+r.optString("token")+"\nUse a compatible local MCP client or trusted relay. Do not publish this port or token.";
        new AlertDialog.Builder(this).setTitle("Local assistant connection").setMessage(msg).setNegativeButton("Close",null).setPositiveButton("Copy credentials",(d,w)->{android.content.ClipboardManager cb=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);cb.setPrimaryClip(android.content.ClipData.newPlainText("Zeddy local credentials",msg));toast("Credentials copied. Keep private.");}).show();
    }
    void xrayPicker(){
        String[] labels={"Brain inventory","Pathways","Characters","Training answers","Sleep events","Checkpoint history","Exam aggregates"};
        String[] actions={"xray-brain","xray-pathways","xray-characters","xray-answers","xray-sleep","xray-history","xray-exam"};
        new AlertDialog.Builder(this).setTitle("Export an X-ray").setItems(labels,(d,w)->xrayPage(actions[w],labels[w],0)).setNegativeButton("Cancel",null).show();
    }
    void xrayPage(String action,String title,int offset){
        act(action,obj("offset",offset),r->{String md="# Zeddybase "+title+"\n\nCommitted data unless marked trial telemetry.\n\n```json\n"+r.toString()+"\n```\n";JSONObject report=obj("filename","Zeddybase-"+action+"-"+offset+".md");try{report.put("markdown",md);}catch(Exception ignored){}AlertDialog.Builder d=new AlertDialog.Builder(this).setTitle(title).setMessage("Page starting at "+offset+". Export this page for your assistant.").setNegativeButton("Close",null).setNeutralButton("Save Markdown",(x,y)->saveDocument(report));if(!r.isNull("next_offset"))d.setPositiveButton("Next page",(x,y)->xrayPage(action,title,r.optInt("next_offset")));d.show();});
    }
    void reportPicker(){new AlertDialog.Builder(this).setTitle("Save run report").setItems(new String[]{"Before run (pre)","During run (latest committed save)","After run (post)"},(d,w)->act("run-report",obj("phase",new String[]{"pre","during","post"}[w]),this::saveDocument)).setNegativeButton("Cancel",null).show();}
    void packHelp(){
        String prompt="Make two downloadable UTF-8 files for MyZeddy. lessons.md (max 64 KiB) must have exactly one fenced json block containing {\"schema\":\"zeddy-lessons-v1\",\"rows\":[[\"manual\",\"question\",\"answer\"]]}. Use my 1–100 Q/A pairs in order, up to 4096 bytes per field. exam.json must be plain JSON {\"title\":\"My Exam\",\"items\":[{\"subject\":\"Skill\",\"prompt\":\"new question\",\"answer\":\"expected answer\"}]}. Use 1–250 unique unseen prompts, no overlap with lessons, fields up to 2048 bytes, title 1–60 English letters or digits and spaces starting with a letter or digit. Replace examples. Preserve exact whitespace, case and emoji. Use nonempty strings. Never append EOS. Ask for missing instructions. Verify counts and overlap.";
        new AlertDialog.Builder(this).setTitle("Make files with GPT")
            .setMessage("Copy the request and paste it into your assistant with your lesson pairs and exam goals. Save both files.\n\n1. Import the .md in Workshop and validate it. Each run takes 100 lessons.\n2. In Sealed exams, import the .json, review, save and seal it.\n3. Add the complete set to the queue and choose its exam.\n\nThe copied request contains no personal lessons or exam data.")
            .setNegativeButton("Close",null).setPositiveButton("Copy request",(d,w)->{
                android.content.ClipboardManager cm=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
                cm.setPrimaryClip(android.content.ClipData.newPlainText("MyZeddy",prompt));
                toast("Request copied.");
            }).show();
    }

    JSONObject draftArgs(String op){
        JSONObject a=obj("op",op);
        try{a.put("expected",rows());}catch(Exception e){throw new IllegalStateException(e);}
        return a;
    }

    void changeDraft(JSONObject a,String title){
        act("draft-manage",a,r->{
            JSONArray next=r.optJSONArray("rows");
            StringBuilder msg=new StringBuilder(rows().length()+" → "+next.length()+" lessons. Queue and learned weights stay unchanged.");
            if(a.optString("op").equals("archive"))msg.append("\nSaved privately on this device. Export Markdown for a portable copy.");
            if(a.optString("op").equals("packet"))msg.append("\nLater lessons move up.");
            if(next.length()>0)msg.append("\n\n").append(next.toString());
            new AlertDialog.Builder(this).setTitle(title).setMessage(msg.toString())
                .setNegativeButton("Cancel",null).setPositiveButton("Confirm",(d,w)->{
                    try{a.put("confirm",true);a.put("token",r.getString("token"));}
                    catch(Exception e){toast("Refresh and retry.");return;}
                    act("draft-manage",a,v->{packet=0;update(v);});
                }).show();
        });
    }

    void editLesson(int i){
        JSONArray item=rows().optJSONArray(i);
        JSONObject a=draftArgs("edit");
        LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);
        EditText q=input(form,"Question"),ans=input(form,"Answer");
        q.setText(item.optString(1));ans.setText(item.optString(2));
        new AlertDialog.Builder(this).setTitle("Edit lesson "+(i+1)).setView(form)
            .setNegativeButton("Cancel",null).setPositiveButton("Review",(d,w)->{
                try{a.put("index",i);a.put("question",q.getText().toString());a.put("answer",ans.getText().toString());}
                catch(Exception e){toast("Check both fields.");return;}
                changeDraft(a,"Save as a manual lesson?");
            }).show();
    }

    void restoreDraft(){
        act("draft-manage",draftArgs("archives"),r->{
            JSONArray names=r.optJSONArray("names");
            if(names.length()==0){toast("No archived drafts.");return;}
            String[] options=new String[names.length()];
            for(int i=0;i<options.length;i++)options[i]=names.optString(i).substring(0,15)+" UTC";
            new AlertDialog.Builder(this).setTitle("Restore private draft").setItems(options,(d,i)->{
                JSONObject a=draftArgs("restore");
                try{a.put("name",names.getString(i));}catch(Exception e){return;}
                changeDraft(a,"Restore these lessons?");
            }).setNegativeButton("Cancel",null).show();
        });
    }

    void chooseImport(String md){
        if(rows().length()==0){appendImport(md);return;}
        new AlertDialog.Builder(this).setTitle("Import into "+rows().length()+" draft lessons")
            .setMessage("Replace removes the current draft after review. Export or archive first to keep a copy.")
            .setNegativeButton("Cancel",null).setNeutralButton("Append",(d,w)->appendImport(md))
            .setPositiveButton("Replace all",(d,w)->{
                JSONObject a=draftArgs("replace");
                try{a.put("markdown",md);}catch(Exception e){return;}
                changeDraft(a,"Replace entire draft?");
            }).show();
    }
    void appendImport(String md){
        JSONObject args=obj("markdown",md);
        act("import-check",args,r->previewDialog("Import checked lessons",r,()->{
            try{args.put("approved_sha256",r.optString("sha256"));}catch(Exception e){return;}
            act("draft-import",args,this::update);
        }));
    }

    void importPack(){if(busy)return;documentPending=true;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("*/*");try{startActivityForResult(i,PICK_MD);}catch(Exception e){documentPending=false;toast("No file picker available.");}}
    void saveDocument(JSONObject d){act("workspace-status",new JSONObject(),r->{if(r.optBoolean("configured"))new AlertDialog.Builder(this).setTitle("Save Markdown").setItems(new String[]{"Shared MyZeddy folder","Choose another location"},(a,b)->{if(b==0)act("workspace-export",d,x->toast("Saved to shared MyZeddy folder."));else saveDocumentPicker(d);}).setNegativeButton("Cancel",null).show();else saveDocumentPicker(d);});}
    void saveDocumentPicker(JSONObject d){pendingMd=d.optString("markdown");if(pendingMd.isEmpty()){toast("There is no report to save.");return;}
        Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("text/markdown");i.putExtra(Intent.EXTRA_TITLE,d.optString("filename","Zeddy.md"));documentPending=true;
        try{startActivityForResult(i,SAVE_MD);}catch(Exception e){documentPending=false;pendingMd="";toast("No file saver available.");}}
    void documentCall(String action,JSONObject args,Result callback){
        busy=true;io.execute(()->{try{JSONObject result=call(action,args);runOnUiThread(()->{busy=false;callback.run(result);});}catch(Exception e){runOnUiThread(()->{busy=false;toast(e.getMessage());});}});
    }
    void openObservatory(){try{startActivity(new Intent(Intent.ACTION_VIEW,Uri.parse("https://myzeddy.neocities.org/observatory.html")));}catch(Exception e){toast("Open myzeddy.neocities.org/observatory.html in your browser.");}}
    void scanReview(){if(school){openOther();return;}new AlertDialog.Builder(this).setTitle("Export detailed brain scan?").setMessage("Includes recent verified checkpoints, byte and character exposure, pathway history, Sleep trials and aggregate exams. The most recent 100 lesson observations can optionally include private question and answer text. Never includes sealed exam items or backup credentials. No training or upload.").setNegativeButton("Cancel",null).setNeutralButton("Include lesson text",(x,y)->{JSONObject a=new JSONObject();try{a.put("include_answers",true);}catch(Exception ignored){}act("scan-create",a,this::saveScan);}).setPositiveButton("Metrics only",(x,y)->act("scan-create",new JSONObject(),this::saveScan)).show();}
    void saveScan(JSONObject d){pendingScanHash=d.optString("sha256");Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("application/zip");i.putExtra(Intent.EXTRA_TITLE,d.optString("filename","Zeddy-Observatory-scan.zip"));documentPending=true;try{startActivityForResult(i,SAVE_SCAN);}catch(Exception e){documentPending=false;toast("File saver unavailable.");}}
    android.graphics.Bitmap emojiBitmap(String a,String b){android.graphics.Bitmap bm=android.graphics.Bitmap.createBitmap(512,512,android.graphics.Bitmap.Config.ARGB_8888);android.graphics.Canvas cv=new android.graphics.Canvas(bm);android.graphics.Paint p=new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);p.setTextAlign(android.graphics.Paint.Align.CENTER);p.setTextSize(250);cv.save();cv.rotate(-8,177,255);cv.drawText(a,177,310,p);cv.restore();p.setTextSize(195);cv.save();cv.rotate(9,335,310);cv.drawText(b,335,375,p);cv.restore();return bm;}
    void emojiKitchen(){LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);form.setPadding(dp(20),dp(8),dp(20),dp(8));ImageView preview=new ImageView(this);preview.setAdjustViewBounds(true);preview.setImageBitmap(emojiBitmap(emojiA,emojiB));form.addView(preview,new LinearLayout.LayoutParams(-1,dp(180)));label(form,"First emoji");EditText a=input(form,"First emoji");a.setText(emojiA);a.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(40)});label(form,"Second emoji");EditText b=input(form,"Second emoji");b.setText(emojiB);btn(form,"Browse first emoji",false,()->pickEmoji("First emoji",a::setText));btn(form,"Browse second emoji",false,()->pickEmoji("Second emoji",b::setText));b.setFilters(new android.text.InputFilter[]{new android.text.InputFilter.LengthFilter(40)});
        android.text.TextWatcher watch=new android.text.TextWatcher(){public void beforeTextChanged(CharSequence s,int start,int count,int after){}public void onTextChanged(CharSequence s,int start,int before,int count){preview.setImageBitmap(emojiBitmap(a.getText().toString(),b.getText().toString()));}public void afterTextChanged(android.text.Editable e){}};a.addTextChangedListener(watch);b.addTextChangedListener(watch);
        text(form,"Original local emoji pair art. Uses your Android font, not Google’s proprietary stickers. PNG art is cosmetic; Zeddy learns Unicode text bytes, not images.",14,MUTED,false);
        new AlertDialog.Builder(this).setTitle("Emoji kitchen").setView(form).setNegativeButton("Close",null).setNeutralButton("Copy pair as text",(x,y)->{android.content.ClipboardManager cm=(android.content.ClipboardManager)getSystemService(CLIPBOARD_SERVICE);if(cm!=null)cm.setPrimaryClip(android.content.ClipData.newPlainText("Emoji pair",a.getText().toString()+b.getText().toString()));toast("Unicode pair copied.");}).setPositiveButton("Save PNG",(x,y)->{emojiA=a.getText().toString();emojiB=b.getText().toString();Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("image/png");i.putExtra(Intent.EXTRA_TITLE,"MyZeddy-emoji-pair.png");documentPending=true;try{startActivityForResult(i,SAVE_EMOJI);}catch(Exception e){documentPending=false;toast("File saver unavailable.");}}).show();}
    void saveEmoji(Uri uri){final String a=emojiA,b=emojiB;io.execute(()->{try(OutputStream out=getContentResolver().openOutputStream(uri,"wt")){if(out==null||!emojiBitmap(a,b).compress(android.graphics.Bitmap.CompressFormat.PNG,100,out))throw new IOException("Could not save PNG.");runOnUiThread(()->toast("Emoji pair saved."));}catch(Exception e){runOnUiThread(()->toast("PNG save failed."));}});}
    void saveBackup(JSONObject d){
        pendingBackupHash=d.optString("sha256");Intent i=new Intent(Intent.ACTION_CREATE_DOCUMENT);i.addCategory(Intent.CATEGORY_OPENABLE);i.setType("application/zip");i.putExtra(Intent.EXTRA_TITLE,d.optString("filename","MyZeddy-backup.zip"));documentPending=true;
        try{startActivityForResult(i,SAVE_BACKUP);}catch(Exception e){documentPending=false;toast("Backup saver unavailable.");}
    }
    void reviewBackup(JSONObject v){
        new AlertDialog.Builder(this).setTitle("Restore this private backup?").setMessage("Seed "+v.optInt("seed")+" · committed save "+v.optString("save","none")+" · released lessons "+v.optInt("lessons")+"\n\nThe current workspace and draft are archived in private storage; launch authorization and automatic progression are not restored. This does not start training.").setNegativeButton("Cancel",null).setPositiveButton("Archive current and restore",(x,y)->{
            JSONObject a=obj("approval",v.optString("approval"));try{a.put("confirm",true);}catch(Exception ignored){}act("backup-restore",a,r->refresh());
        }).show();
    }
    @Override protected void onActivityResult(int req,int result,Intent data){super.onActivityResult(req,result,data);documentPending=false;
        if(result!=RESULT_OK||data==null||data.getData()==null){pendingMd="";return;}
        final Uri uri=data.getData();
        if(req==SAVE_EMOJI){saveEmoji(uri);return;}
        if(req==SAVE_SCAN){JSONObject a=obj("uri",uri.toString());try{a.put("sha256",pendingScanHash);}catch(Exception ignored){}pendingScanHash="";documentCall("scan-save-uri",a,r->new AlertDialog.Builder(this).setTitle("Brain scan saved").setMessage("Your private scan stays on your device. Open the Observatory and choose the ZIP locally. No upload to the server.").setNegativeButton("Close",null).setPositiveButton("Open Observatory",(x,y)->openObservatory()).show());return;}
        if(req==SAVE_BACKUP){JSONObject a=obj("uri",uri.toString());try{a.put("sha256",pendingBackupHash);}catch(Exception ignored){}pendingBackupHash="";documentCall("backup-save-uri",a,r->toast("Backup saved and verified. Keep it private."));return;}
        if(req==PICK_BACKUP){documentCall("backup-open-uri",obj("uri",uri.toString()),this::reviewBackup);return;}
        if(req==PICK_WORKSPACE){try{int flags=data.getFlags()&(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);if(flags!=(Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION))throw new SecurityException("Read and write folder access required.");getContentResolver().takePersistableUriPermission(uri,Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION);act("workspace-configure",obj("uri",uri.toString()),r->toast("Shared MyZeddy workspace created."));}catch(Exception e){toast("Folder permission failed: "+e.getMessage());}return;}
        if(req==SAVE_MD){final String md=pendingMd;pendingMd="";busy=true;io.execute(()->{try(OutputStream o=getContentResolver().openOutputStream(uri,"wt")){if(o==null)throw new IOException("Cannot open file");o.write(md.getBytes(StandardCharsets.UTF_8));o.flush();runOnUiThread(()->{busy=false;toast("Document saved.");});}catch(Exception e){runOnUiThread(()->{busy=false;toast("Save failed: "+e.getMessage());});}});return;}
        if(req!=PICK_MD&&req!=PICK_EXAM)return;busy=true;io.execute(()->{try(InputStream in=getContentResolver().openInputStream(uri)){if(in==null)throw new IOException("Cannot open file");ByteArrayOutputStream b=new ByteArrayOutputStream();byte[] buf=new byte[4096];int n;while((n=in.read(buf))!=-1){if(b.size()+n>(req==PICK_EXAM?400000:65536))throw new IOException("File too large");b.write(buf,0,n);}String md=StandardCharsets.UTF_8.newDecoder().decode(java.nio.ByteBuffer.wrap(b.toByteArray())).toString();
            runOnUiThread(()->{busy=false;if(req==PICK_EXAM){JSONObject e=obj("text",md);try{e.put("format","json");}catch(Exception ex){}act("exam-preview",e,r->examReview(r.optJSONObject("doc"),r.optString("approval"),false));return;}chooseImport(md);});
        }catch(Exception e){runOnUiThread(()->{busy=false;toast("Import failed: "+e.getMessage());});}});
    }
    void previewDialog(String title,JSONObject checked,Runnable accept){JSONArray rows=checked.optJSONArray("rows");if(rows==null||rows.length()==0){toast("No eligible lessons.");return;}StringBuilder text=new StringBuilder(rows.length()+" checked lessons. "+(title.startsWith("Queue")?"This saves a planned run, not a released set.":"This only adds to the draft.")+"\n\n");
        for(int i=0;i<rows.length();i++){JSONArray row=rows.optJSONArray(i);if(row!=null)text.append(i+1).append(". ").append(row.optString(1)).append(" → ").append(row.optString(2)).append("\n");}
        new AlertDialog.Builder(this).setTitle(title).setMessage(text.toString()).setNegativeButton("Cancel",null).setPositiveButton(title.startsWith("Queue")?"Add to queue":"Add to draft",(a,b)->accept.run()).show();
    }
    void generator(){int available=100-rows().length();if(available<=0){toast("This set is already full.");return;}
        LinearLayout form=new LinearLayout(this);form.setOrientation(LinearLayout.VERTICAL);form.setPadding(dp(20),dp(8),dp(20),dp(8));
        label(form,"Number of new questions (1–"+available+")");EditText count=input(form,"25");count.setInputType(android.text.InputType.TYPE_CLASS_NUMBER);count.setText(String.valueOf(Math.min(25,available)));
        label(form,"Character byte group");Spinner group=new Spinner(this);group.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Mixed (4 → 1)","1 byte","2 bytes","3 bytes","4 bytes"}));form.addView(group);
        label(form,"Lesson format");Spinner style=new Spinner(this);style.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Plain copy","Character + period","Character + space + period"}));form.addView(style);
        text(form,"Uses approved character inventory. Skips questions already built, drafted or sealed. Identical review lessons can still be added manually.",14,MUTED,false);
        new AlertDialog.Builder(this).setTitle("Generate new questions").setView(form).setNegativeButton("Cancel",null).setPositiveButton("Check preview",(d,w)->{try{int n=Integer.parseInt(count.getText().toString());JSONObject a=new JSONObject();a.put("count",n);a.put("bytes",new String[]{"all","1","2","3","4"}[group.getSelectedItemPosition()]);a.put("style",new String[]{"plain","period","space-period"}[style.getSelectedItemPosition()]);
            act("generate-check",a,r->previewDialog("Generated questions",r,()->{try{a.put("approved_sha256",r.optString("sha256"));}catch(Exception ignored){}act("draft-generate",a,this::update);}));
        }catch(Exception e){toast("Enter a valid question count.");}}).show();
    }

    void examHome(){
        headline("Sealed exams","Lessons teach. Exams measure learning using unseen prompts. Exam questions never enter training.");
        text(body,"Guided sets already include an exam. For a custom set, save a private exam draft, seal it and assign it in Queue. Exams are immutable once sealed; results are aggregates.",15,MUTED,false);
        btn(body,"➕ Add one exam question",true,()->act("exam-draft",new JSONObject(),r->examAddOne(r.optJSONObject("draft"))));
        btn(body,"✏️ Make / edit exam in bulk",false,()->act("exam-draft",new JSONObject(),r->{JSONObject d=r.optJSONObject("draft");examEditor(d);}));
        btn(body,"📥 Import exam JSON",false,()->{documentPending=true;Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);i.setType("*/*");i.addCategory(Intent.CATEGORY_OPENABLE);startActivityForResult(i,PICK_EXAM);});
        btn(body,"🎲 Generate exam · RNG + rules",false,()->examGenerator());
        btn(body,"📋 Review private draft / seal",true,()->act("exam-draft",new JSONObject(),r->{JSONObject d=r.optJSONObject("draft");if(d==null){toast("Create an exam draft first.");return;}examReview(d,null,true);}));
        btn(body,"🔒 Sealed exam library",false,()->act("exam-library",new JSONObject(),r->{JSONArray a=r.optJSONArray("exams");StringBuilder b=new StringBuilder();for(int i=0;a!=null&&i<a.length();i++){JSONObject e=a.optJSONObject(i);b.append(e.optString("label")).append(" · ").append(e.optInt("items")).append(" items\n").append(e.optString("subjects")).append("\n").append(e.optString("sha256")).append("\n\n");}new AlertDialog.Builder(this).setTitle("Sealed catalog · counts only").setMessage(b.toString()).setPositiveButton("Close",null).show();}));
        btn(body,"📚 Assign exam in Workshop queue",false,()->{examOpen=false;openQueue();});
        btn(body,"📖 Zeddy101 · exam help",false,()->openHelp());
        btn(body,"Back",false,()->{examOpen=false;render();});
    }
    LinearLayout examForm(){LinearLayout f=new LinearLayout(this);f.setOrientation(LinearLayout.VERTICAL);f.setPadding(dp(20),dp(8),dp(20),dp(8));return f;}
    void examAddOne(JSONObject existing){
        LinearLayout f=examForm();label(f,"Exam name");EditText title=input(f,"My independent exam");if(existing!=null)title.setText(existing.optString("title"));label(f,"Subject");EditText subject=input(f,"Arithmetic");label(f,"Unseen question");EditText question=input(f,"3 + 9 =");label(f,"Correct answer");EditText answer=input(f,"12");ScrollView sc=new ScrollView(this);sc.addView(f);
        new AlertDialog.Builder(this).setTitle("Add one exam question").setView(sc).setNegativeButton("Cancel",null).setPositiveButton("Check preview",(a,b)->{try{JSONObject doc=new JSONObject();doc.put("title",title.getText().toString());JSONArray list=existing==null?new JSONArray():new JSONArray(existing.optJSONArray("items").toString());JSONObject item=obj("subject",subject.getText().toString());item.put("prompt",question.getText().toString());item.put("answer",answer.getText().toString());list.put(item);doc.put("items",list);JSONObject args=obj("text",doc.toString());args.put("format","json");act("exam-preview",args,r->examReview(r.optJSONObject("doc"),r.optString("approval"),false));}catch(Exception e){toast("Enter the exam fields.");}}).show();
    }
    void examEditor(JSONObject d){
        LinearLayout f=examForm();label(f,"Exam name");EditText name=input(f,"My independent exam");label(f,"One line per question: subject TAB prompt TAB expected answer");EditText items=input(f,"Arithmetic\t3 + 9 =\t12");items.setSingleLine(false);items.setMinLines(4);
        if(d!=null){name.setText(d.optString("title"));JSONArray a=d.optJSONArray("items");StringBuilder b=new StringBuilder();for(int i=0;a!=null&&i<a.length();i++){JSONObject x=a.optJSONObject(i);b.append(x.optString("subject")).append("\t").append(x.optString("prompt")).append("\t").append(x.optString("answer")).append("\n");}items.setText(b.toString());}
        ScrollView scroll=new ScrollView(this);scroll.addView(f);
        new AlertDialog.Builder(this).setTitle("Author exam questions").setView(scroll).setNegativeButton("Cancel",null).setPositiveButton("Check preview",(a,b)->{JSONObject req=obj("title",name.getText().toString());try{req.put("text",items.getText().toString());req.put("format","tsv");}catch(Exception e){}act("exam-preview",req,r->examReview(r.optJSONObject("doc"),r.optString("approval"),false));}).show();
    }
    void examGenerator(){
        LinearLayout f=examForm();label(f,"Exam name");EditText name=input(f,"My independent exam");label(f,"Number of questions (1–250)");EditText count=input(f,"25");count.setText("25");label(f,"RNG seed (blank = random)");EditText seed=input(f,"Optional");label(f,"Rule");Spinner rule=new Spinner(this);rule.setAdapter(new ArrayAdapter<String>(this,android.R.layout.simple_spinner_dropdown_item,new String[]{"Addition","Subtraction","Mixed arithmetic","Exact copy from candidates"}));f.addView(rule);label(f,"Arithmetic min / max");EditText lo=input(f,"0");lo.setText("0");EditText hi=input(f,"99");hi.setText("99");label(f,"Copy candidates (one per line; only used for copy)");EditText pool=input(f,"Candidate prompts");pool.setSingleLine(false);pool.setMinLines(2);ScrollView sc=new ScrollView(this);sc.addView(f);
        new AlertDialog.Builder(this).setTitle("RNG + rules").setView(sc).setNegativeButton("Cancel",null).setPositiveButton("Check preview",(a,b)->{try{JSONObject req=obj("title",name.getText().toString());req.put("mode","rng");req.put("count",Integer.parseInt(count.getText().toString()));if(!seed.getText().toString().trim().isEmpty())req.put("seed",Long.parseLong(seed.getText().toString()));req.put("rule",new String[]{"addition","subtraction","mixed","copy"}[rule.getSelectedItemPosition()]);req.put("min",Integer.parseInt(lo.getText().toString()));req.put("max",Integer.parseInt(hi.getText().toString()));JSONArray candidates=new JSONArray();for(String line:pool.getText().toString().split("\n"))if(!line.isEmpty())candidates.put(line);req.put("candidates",candidates);act("exam-preview",req,r->examReview(r.optJSONObject("doc"),r.optString("approval"),false));}catch(Exception e){toast("Enter valid exam rules and numbers.");}}).show();
    }
    void examReview(JSONObject d,String approval,boolean saved){
        if(d==null)return;JSONArray a=d.optJSONArray("items");StringBuilder b=new StringBuilder(d.optString("title")+" · "+(a==null?0:a.length())+" independent questions\n");if(d.has("rule"))b.append("Rules: ").append(d.optString("rule")).append("\n");b.append("\n");for(int i=0;a!=null&&i<a.length();i++){JSONObject x=a.optJSONObject(i);b.append(i+1).append(". [").append(x.optString("subject")).append("] ").append(x.optString("prompt")).append(" → ").append(x.optString("answer")).append("\n");}
        new AlertDialog.Builder(this).setTitle(saved?"Private exam draft":"Review independent exam").setMessage(b.toString()).setNegativeButton("Cancel",null).setNeutralButton("Edit",(x,y)->examEditor(d)).setPositiveButton(saved?"Review seal":"Save private draft",(x,y)->{if(saved){act("exam-seal-preview",new JSONObject(),r->new AlertDialog.Builder(this).setTitle("Seal this exam permanently?").setMessage("This locks its exact questions and answers. It cannot be edited or used as lessons. No training starts.\n"+r.optString("file")+"\nSHA-256: "+r.optString("sha256")).setNegativeButton("Cancel",null).setPositiveButton("Seal",(z,w)->{JSONObject req=obj("approval",r.optString("approval"));try{req.put("confirm",true);}catch(Exception e){}act("exam-seal",req,res->{toast("Exam sealed. Assign it in the run queue.");refresh();});}).show());}else{JSONObject req=obj("doc",d);try{req.put("approval",approval);}catch(Exception e){}act("exam-save-draft",req,r->toast("Private exam draft saved. Review and seal when ready."));}}).show();
    }
    JSONArray queued(){JSONArray q=draft.optJSONArray("queue");return q==null?new JSONArray():q;}
    void queueHome(){headline("Run queue","Plan up to four sequential 100-question sets for the same Zeddy.");
        JSONArray q=queued();LinearLayout summary=col(body,PANEL);text(summary,q.length()+" / 4 runs planned",24,ACCENT,true);
        JSONObject seq=status.optJSONObject("sequence");
        text(summary,seq!=null&&seq.optBoolean("armed")?"Armed · exact approved sequence":"Held · Explicit release and start",15,GREEN,true);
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
        if(rows().length()==100)btn(body,"📋 Add from Review",true,()->gotoTab(2));
        if(q.length()>0)btn(body,"✅ Recheck entire queue",false,()->act("queue-check",new JSONObject(),d->new AlertDialog.Builder(this).setTitle("Queue validation passed").setMessage(d.optInt("count")+" planned questions\n"+d.optInt("exams_checked")+" sealed exams checked. No release or training occurred.").setPositiveButton("OK",null).show()));
        if(q.length()>0)btn(body,"Release next reviewed set",true,()->{if(school){openOther();return;}if(status.optBoolean("release_enabled"))releaseNext();else authorizeOwner(this::releaseNext);});
        if(q.length()>0)btn(body,"Review automatic sequence",false,()->act("sequence-preview",new JSONObject(),p->{
            JSONObject plan=p.optJSONObject("plan");JSONArray remaining=plan==null?null:plan.optJSONArray("remaining");
            String msg="Current released set + "+(remaining==null?0:remaining.length())+" reviewed queued sets. "+p.optString("explanation");
            AlertDialog.Builder dialog=new AlertDialog.Builder(this).setTitle("Automatic sequence review").setMessage(msg+(p.optBoolean("authorized")?"":"\n\nLaunch gate closed; preview only.")).setNegativeButton("Close",null);
            if(p.optBoolean("authorized"))dialog.setPositiveButton("Arm sequence",(x,y)->act("sequence-arm",obj("approval",p.optString("approval")),r->refresh()));
            dialog.show();
        }));
        if(q.length()>0)btn(body,"🛑 Keep queue on hold",false,()->act("sequence-hold",new JSONObject(),r->act("queue-hold",obj("held",true),z->refresh())));
        btn(body,"ℹ️ Intervention and rollback explained",false,()->new AlertDialog.Builder(this).setTitle("Control your Zeddy").setMessage("HOLD: prevents the next set from starting. No learned work is removed.\n\nSTOP + SAVE: ends at the next committed 25-lesson checkpoint; the current Sleep may finish first.\n\nPRE-SLEEP PAUSE: stop before consolidation and examine the saved awake state. Requires exact approval to continue.\n\nSTOP NOW (developer): work since the last committed save can be repeated on resume.\n\nROLLBACK: choosing an earlier committed checkpoint abandons later learned progress on the active path. Preserve the later history and create an explicit authorized restore/fork. Restarting from zero with changed prior materials uses a new seed. Rollback archives later committed files using a digest-approved transaction. Apply and recovery remain locked until owner authorization.").setPositiveButton("Understood",null).show());
    }
    void moveSet(String id,int dir){JSONObject a=obj("id",id);try{a.put("direction",dir);}catch(Exception ignored){}act("queue-move",a,this::update);}
    void removeSet(String id,boolean restore){JSONObject a=obj("id",id);try{a.put("confirm",true);a.put("restore",restore);}catch(Exception ignored){}act("queue-remove",a,this::update);}

}
