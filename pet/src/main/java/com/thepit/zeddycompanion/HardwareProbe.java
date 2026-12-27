package com.thepit.zeddycompanion;
import android.app.ActivityManager;
import android.content.*;
import android.os.*;
import org.json.JSONObject;
import java.io.File;
/** Reads public Android metrics, never changes OS settings. */
public final class HardwareProbe {
    private final Context context;
    public HardwareProbe(Context c){context=c.getApplicationContext();}
    public String snapshot(){
        JSONObject d=new JSONObject();
        try{PowerManager p=context.getSystemService(PowerManager.class);if(p!=null)d.put("thermal_level",p.getCurrentThermalStatus());}catch(Exception ignored){}
        try{Intent b=context.registerReceiver(null,new IntentFilter(Intent.ACTION_BATTERY_CHANGED));if(b!=null){
            int level=b.getIntExtra(BatteryManager.EXTRA_LEVEL,-1),scale=b.getIntExtra(BatteryManager.EXTRA_SCALE,-1);
            if(level>=0&&scale>0)d.put("battery_pct",100.0*level/scale);
            if(b.hasExtra(BatteryManager.EXTRA_TEMPERATURE)){int t=b.getIntExtra(BatteryManager.EXTRA_TEMPERATURE,Integer.MIN_VALUE);if(t!=Integer.MIN_VALUE)d.put("battery_c",t/10.0);}
        }}catch(Exception ignored){}
        try{ActivityManager a=context.getSystemService(ActivityManager.class);if(a!=null){ActivityManager.MemoryInfo m=new ActivityManager.MemoryInfo();a.getMemoryInfo(m);d.put("ram_mib",m.availMem/1048576L);}}catch(Exception ignored){}
        try{d.put("storage_mib",new StatFs(context.getFilesDir().getAbsolutePath()).getAvailableBytes()/1048576L);}catch(Exception ignored){}
        try{d.put("available_processors",Runtime.getRuntime().availableProcessors());}catch(Exception ignored){}
        return d.toString();
    }
}
