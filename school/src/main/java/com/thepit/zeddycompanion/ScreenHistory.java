package com.thepit.zeddycompanion;
import java.util.ArrayDeque;
final class ScreenHistory {
    private final ArrayDeque<Integer> stack=new ArrayDeque<>();
    void push(int tab,int packet){if(stack.size()==64)stack.removeFirst();stack.addLast(tab*4+packet);}
    int pop(){return stack.isEmpty()?-1:stack.removeLast();}
    int[] snapshot(){return stack.stream().mapToInt(Integer::intValue).toArray();}
    void restore(int[] entries){stack.clear();if(entries!=null)for(int v:entries)if(v>=0&&v<20)push(v/4,v%4);}
}
