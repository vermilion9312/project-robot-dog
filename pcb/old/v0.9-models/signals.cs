// 0.1 mm octile A* with fixed copper, via and layer masks prepared by route_board.py.
// Build with .NET Framework csc /optimize+. Run inside an isolated work directory.
using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
class Signals {
    const int W=901,H=1681,S=W*H;
    static short[][] mask=new short[7][];
    static byte[] zone, cost;
    static int[] prev=new int[2*S], dist=new int[2*S], touched=new int[2*S];
    static int nt=0, size=0;
    static int[] dx={1,1,0,-1,-1,-1,0,1},dy={0,1,1,1,0,-1,-1,-1};
    struct Node {public int p,g,f;}
    static Node[] heap=new Node[2*S];
    static void push(int p,int g,int f,int from){
        if(dist[p]==0)touched[nt++]=p;
        dist[p]=g;prev[p]=from;
        int i=++size;
        while(i>1 && heap[i/2].f>f){heap[i]=heap[i/2];i/=2;}
        heap[i]=new Node{p=p,g=g,f=f};
    }
    static Node pop(){
        Node n=heap[1],v=heap[size--];int i=1;
        while(i*2<=size){
            int j=2*i;
            if(j<size && heap[j+1].f<heap[j].f)j++;
            if(heap[j].f>=v.f)break;
            heap[i]=heap[j];i=j;
        }
        heap[i]=v;return n;
    }
    static int oct(int x,int y){
        x=Math.Abs(x);y=Math.Abs(y);
        return Math.Max(x,y)*10+Math.Min(x,y)*4;
    }
    static int[] widths={18,25,40,60};
    static int[][] offsets=new int[16][];
    static void init(){
        for(int i=0;i<4;i++)for(int j=0;j<4;j++){
            var v=new List<int>();
            // For grid nodes include a half-sample allowance for the segment
            // between them. Closest parallel diagonals are 0.07071 mm apart.
            double r=(widths[i]+widths[j]+40)*.05+.08;
            for(int y=-10;y<=10;y++)for(int x=-10;x<=10;x++)
                if(x*x+y*y<=r*r)v.Add(y*W+x);
            offsets[i*4+j]=v.ToArray();
        }
    }
    static void mark(int pos,int w,short net){
        int p=pos%S,l=pos/S;
        for(int a=0;a<4;a++){
            for(int k=0;k<2;k++){
                if((a==3 && k==1) || (a<3 && w!=3 && l!=k))continue;
                short[] m=mask[a*2+k];
                foreach(int d in offsets[w*4+a]){
                    int q=d+p;
                    if(q<0||q>=S)continue;
                    if(m[q]==0)m[q]=net;
                    else if(m[q]!=net)m[q]=-1;
                    if(w==3&&a==3)m[q]=-1;
                }
            }
        }
    }
    static int[] search(int[] t){
        int net=t[0],w=t[1],x=t[2],y=t[3],a=t[4],tx=t[5],ty=t[6],b=t[7],plane=t[8];
        int start=y*W+x,goal=ty*W+tx;
        while(nt>0)dist[touched[--nt]]=0;
        size=0;
        for(int k=0;k<2;k++){
            if((a&(1<<k))==0)continue;
            if(mask[2*w+k][start]!=0&&mask[2*w+k][start]!=net)continue;
            push(start+k*S,1,1,-1);
        }
        while(size>0){
            Node n=pop();int p=n.p,g=n.g;
            if(g!=dist[p])continue;
            int h=p%S,l=p/S,u=h%W,v=h/W;
            if(plane!=0? ((zone[h]&plane)!=0 && (mask[6][h]==0||mask[6][h]==net)):
                       (goal==h&&(b&(1<<l))!=0)){
                List<int> path=new List<int>();
                for(int i=p;i>=0;i=prev[i])path.Add(i);
                path.Reverse();return path.ToArray();
            }
            // Limit the search for trapped pins.
            if(nt>580000)break;
            int last=prev[p]<0?0:p-prev[p];
            short[] m=mask[2*w+l];
            for(int i=0;i<8;i++){
                int d=dx[i]+W*dy[i],q=h+d;
                if(m[q]!=0 && m[q]!=net)continue;
                int score=g+((i&1)==0?10:14);
                if(last!=0 && last!=d && Math.Abs(last)!=S){
                    score+=31;
                    if(Math.Abs(last+d)<2 || Math.Abs(last+d)==W)score+=100;
                }
                if(t[9]!=0 && l==1)score+=t[9];
                score+=cost[p+d];
                if(dist[p+d]!=0&&dist[p+d]<=score)continue;
                int est=plane==0?oct(u+dx[i]-tx,v+dy[i]-ty):0;
                if(plane==2 && v>780)est=(v-780)*10;
                push(p+d,score,score+est*11/10,p);
            }
            if(plane==0 && (mask[6][h]==0||mask[6][h]==net) && t[9]<10){
                int qq=h+(1-l)*S,score=g+615;
                if(dist[qq]==0||dist[qq]>score)push(qq,score,score+oct(u-tx,v-ty),p);
            }
        }
        return null;
    }
    static int[] replay(int[] t,string text){
        if(text=="-")return null;
        int[] r=Array.ConvertAll(text.Split(' '),int.Parse);
        int w=r[0],net=t[0];
        var old=new List<int>();
        int p=r[1];old.Add(p);
        for(int i=2;i<r.Length;i++){
            int q=r[i];
            if(q/S!=p/S){
                if(mask[6][p%S]!=0&&mask[6][p%S]!=net)return null;
                old.Add(q);p=q;continue;
            }
            int d=Math.Sign(q%W-p%W)+W*Math.Sign(q/W-p/W);
            while(p!=q){
                p+=d;
                if(mask[2*w+p/S][p%S]!=0&&mask[2*w+p/S][p%S]!=net)return null;
                old.Add(p);
            }
        }
        if(t[8]!=0 && mask[6][p%S]!=0 && mask[6][p%S]!=net)return null;
        t[1]=w;
        return old.ToArray();
    }
    static void Main(){
        init();
        using(var f=new BinaryReader(File.OpenRead("masks.bin"))){
            for(int i=0;i<7;i++){
                mask[i]=new short[S];
                Buffer.BlockCopy(f.ReadBytes(S*2),0,mask[i],0,2*S);
            }
            zone=f.ReadBytes(S);cost=f.ReadBytes(2*S);
        }
        using(var output=new StreamWriter("result.txt")){
            foreach(var line in File.ReadAllLines("jobs.txt")){
                var pieces=line.Split('|');
                var t=Array.ConvertAll(pieces[0].Split(' '),int.Parse);
                int[] path=pieces.Length==2?replay(t,pieces[1]):null;
                if(path==null)path=search(t);
                if(path==null && t[1]!=0){t[1]=0;path=search(t);}
                if(path==null){output.WriteLine("-");continue;}
                output.Write(t[1]);
                for(int i=0;i<path.Length;i++){
                    int p=path[i];
                    if((i==path.Length-1 && t[8]!=0)||(i>0&&Math.Abs(p-path[i-1])==S))mark(p,3,(short)t[0]);
                    else mark(p,t[1],(short)t[0]);
                    if(i==0 || i==path.Length-1 || p-path[i-1]!=path[i+1]-p)output.Write(" "+p);
                }
                output.WriteLine();
            }
        }
    }
}
