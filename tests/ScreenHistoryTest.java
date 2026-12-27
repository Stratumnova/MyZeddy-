package com.thepit.zeddycompanion;
public class ScreenHistoryTest {
    public static void main(String[] args){
        ScreenHistory h=new ScreenHistory();
        assert h.pop()==-1;
        h.push(0,0);h.push(1,0);h.push(2,0);h.push(2,1);
        ScreenHistory saved=new ScreenHistory();saved.restore(h.snapshot());
        assert saved.pop()==9;assert saved.pop()==8;assert saved.pop()==4;assert saved.pop()==0;assert saved.pop()==-1;
        for(int i=0;i<100;i++)h.push(i%5,i%4);
        assert h.snapshot().length==64;
        System.out.println("PASS: menu/packet back order, activity restore, root and bounded history");
    }
}
