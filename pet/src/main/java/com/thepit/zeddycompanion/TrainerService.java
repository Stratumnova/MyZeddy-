package com.thepit.zeddycompanion;
import android.app.*;
import android.content.Intent;
import android.os.*;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;
import java.io.File;
import java.util.concurrent.*;

public final class TrainerService extends Service {
    private final ExecutorService worker=Executors.newSingleThreadExecutor();
    private boolean started=false;
    private PowerManager.WakeLock wake;
    @Override public IBinder onBind(Intent i){return null;}
    @Override public int onStartCommand(Intent i,int flags,int id){
        if(started)return START_NOT_STICKY;
        final boolean check=i!=null&&"com.thepit.zeddybase.SERVICE_CHECK".equals(i.getAction());
        final String nonce=check?i.getStringExtra("nonce"):null;
        boolean pending=new File(getFilesDir(),"android-launch.json").isFile();
        if((check&&pending)||(!check&&!pending)){stopSelf(id);return START_NOT_STICKY;}
        started=true;
        NotificationManager nm=getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("zeddy-training","Zeddy learning",NotificationManager.IMPORTANCE_LOW));
        Intent home=new Intent(this,MainActivity.class);
        PendingIntent pi=PendingIntent.getActivity(this,1,home,PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT);
        Notification n=new Notification.Builder(this,"zeddy-training").setSmallIcon(R.mipmap.ic_launcher)
            .setContentTitle(check?"MyZeddy service diagnostic":"Zeddy is checking the released run").setContentText(check?"Read-only runtime check. No lessons will run.":"Open MyZeddy to review or stop at a save.").setContentIntent(pi).setOngoing(true).build();
        startForeground(41,n);
        PowerManager power=getSystemService(PowerManager.class);
        wake=power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK,"MyZeddy:training");wake.acquire(6*60*60*1000L);
        worker.execute(()->{
            try{
                if(!Python.isStarted())Python.start(new AndroidPlatform(this));
                if(check)Python.getInstance().getModule("mobile_worker").callAttr("service_selfcheck",getFilesDir().getAbsolutePath(),nonce,power,new HardwareProbe(this));
                else Python.getInstance().getModule("mobile_worker").callAttr("run",getFilesDir().getAbsolutePath(),power,new HardwareProbe(this));
            }catch(Exception e){android.util.Log.w("MyZeddy","Trainer ended or refused; inspect local run status");try{if(!check)Python.getInstance().getModule("mobile_control").callAttr("cancel_pending",getFilesDir().getAbsolutePath());}catch(Exception ignored){}}
            finally{new Handler(Looper.getMainLooper()).post(()->{if(wake!=null&&wake.isHeld())wake.release();stopForeground(STOP_FOREGROUND_REMOVE);stopSelf(id);new Handler(Looper.getMainLooper()).postDelayed(()->android.os.Process.killProcess(android.os.Process.myPid()),500);});}
        });
        return START_NOT_STICKY;
    }
    @Override public void onDestroy(){if(wake!=null&&wake.isHeld())wake.release();worker.shutdownNow();super.onDestroy();}
}
