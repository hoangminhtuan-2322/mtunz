package com.mtunz.web;

import android.app.Activity;
import android.view.Display;
import android.view.Window;
import android.view.WindowManager;
import com.facebook.react.bridge.LifecycleEventListener;
import com.facebook.react.bridge.ReactApplicationContext;
import com.facebook.react.bridge.ReactContextBaseJavaModule;
import com.facebook.react.bridge.ReactMethod;

/** Window refresh hint only: actual frame rate remains under device/OS control. */
public final class FishingRefreshModule extends ReactContextBaseJavaModule implements LifecycleEventListener {
    private final ReactApplicationContext context;
    private volatile int target=0;
    private Window savedWindow;
    private float savedRate;
    FishingRefreshModule(ReactApplicationContext context) {
        super(context);
        this.context=context;
        context.addLifecycleEventListener(this);
    }
    @Override public String getName(){return "FishingRefresh";}
    @ReactMethod public void setTarget(double hz){
        if(hz!=0 && hz!=60 && hz!=120)return;
        target=(int)hz;
        Activity activity=context.getCurrentActivity();
        if(activity!=null)activity.runOnUiThread(()->apply(activity));
    }
    private void restore(){
        if(savedWindow==null)return;
        WindowManager.LayoutParams attrs=savedWindow.getAttributes();
        attrs.preferredRefreshRate=savedRate;
        savedWindow.setAttributes(attrs);
        savedWindow=null;
    }
    private void apply(Activity activity){
        if(target==0||activity.isFinishing()){restore();return;}
        Window window=activity.getWindow();
        if(savedWindow!=window){restore();savedWindow=window;savedRate=window.getAttributes().preferredRefreshRate;}
        float selected=0;
        Display display=activity.getWindowManager().getDefaultDisplay();
        for(Display.Mode mode:display.getSupportedModes()){
            float rate=mode.getRefreshRate();
            if(rate<=target+0.5f && rate>selected)selected=rate;
        }
        WindowManager.LayoutParams attrs=window.getAttributes();
        attrs.preferredRefreshRate=selected;
        window.setAttributes(attrs);
    }
    @Override public void onHostResume(){Activity a=context.getCurrentActivity();if(a!=null)a.runOnUiThread(()->apply(a));}
    @Override public void onHostPause(){restore();}
    @Override public void onHostDestroy(){restore();}
    @Override public void invalidate(){target=0;context.removeLifecycleEventListener(this);Activity a=context.getCurrentActivity();if(a!=null)a.runOnUiThread(this::restore);super.invalidate();}
}
