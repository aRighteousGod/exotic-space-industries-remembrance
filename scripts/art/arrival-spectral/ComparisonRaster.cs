// Offline, orthographic comparison renderer. Uses the exact staged triangle meshes.
// This inexpensive material approximation is used only for density selection.
using System;
using System.IO;

internal static class ComparisonRaster
{
    const int W = 672, Samples = 2;
    const float Iso = .7071067812f;
    static readonly BinaryReader In = new BinaryReader(Console.OpenStandardInput());
    static readonly BinaryWriter Out = new BinaryWriter(Console.OpenStandardOutput());
    static float[] Materials;
    static byte[] Gamma = new byte[4096];

    static float[] Floats(int n)
    {
        var result = new float[n];
        var bytes = In.ReadBytes(4*n);
        if (bytes.Length != 4*n) throw new EndOfStreamException();
        Buffer.BlockCopy(bytes, 0, result, 0, bytes.Length);
        return result;
    }

    static int[] Ints(int n)
    {
        var result = new int[n];
        var bytes = In.ReadBytes(4*n);
        if (bytes.Length != 4*n) throw new EndOfStreamException();
        Buffer.BlockCopy(bytes, 0, result, 0, bytes.Length);
        return result;
    }

    static float Clamp(float x) { return Math.Max(0,Math.Min(1,x)); }

    static int Shade(int m, float nx, float ny, float nz)
    {
        float inv = 1f / (float)Math.Sqrt(Math.Max(1e-18f,nx*nx+ny*ny+nz*nz));
        nx*=inv; ny*=inv; nz*=inv;
        // Normals are in screen right, screen up and toward-camera coordinates.
        if(nz<0) { nx=-nx; ny=-ny; nz=-nz; }
        float lambert = Math.Max(0,-.53f*nx+.67f*ny+.52f*nz);
        float rim = Clamp(1-nz);
        float left = Math.Max(0,-.304f*nx+.383f*ny+.872f*nz);
        float metal=Materials[m+3], rough=Materials[m+4], emit=Materials[m+5], coat=Materials[m+6];
        float shine=(float)Math.Pow(left,12+72*(1-rough))*(.06f+.82f*metal+1.7f*coat);
        float light=.32f+.83f*lambert+emit+.14f*rim*rim;
        int rgba=0;
        for(int c=0;c<3;c++)
        {
            float baseColor=Materials[m+c];
            float spec=(1-metal)*(.93f-.06f*c)+metal*(.3f+.7f*baseColor);
            float linear=baseColor*light+shine*spec;
            // Filmic shoulder followed by display transfer; take a 12-bit LUT sample.
            int k=(int)(4095*Clamp(linear/(.85f+linear*.38f)));
            rgba |= Gamma[k] << (8*c);
        }
        return rgba | ((int)(255*Materials[m+7]+.5f)<<24);
    }

    static void RenderLayer(int nv)
    {
        if(nv==0) { Out.Write(0);Out.Write(0);Out.Write(0);Out.Write(0);return; }
        int nf=In.ReadInt32();
        var v=Floats(nv*3); var triangles=Ints(nf*3); var mat=Ints(nf); var smooth=In.ReadBytes(nf);
        if(smooth.Length!=nf) throw new EndOfStreamException();
        var normal=new float[nv*3];
        var face=new float[nf*3];
        float minX=W,maxX=0,minY=W,maxY=0;
        for(int i=0;i<v.Length;i+=3)
        {
            float y=v[i+1],z=v[i+2];
            v[i]=336+64*v[i]; v[i+1]=336-64*Iso*(y+z); v[i+2]=64*Iso*(z-y);
            minX=Math.Min(minX,v[i]);maxX=Math.Max(maxX,v[i]);minY=Math.Min(minY,v[i+1]);maxY=Math.Max(maxY,v[i+1]);
        }
        int l=Math.Max(0,(int)Math.Floor(minX)-1),r=Math.Min(W,(int)Math.Ceiling(maxX)+1);
        int top=Math.Max(0,(int)Math.Floor(minY)-1),bot=Math.Min(W,(int)Math.Ceiling(maxY)+1);
        int w=r-l,h=bot-top;
        if(w<=0||h<=0) {Out.Write(0);Out.Write(0);Out.Write(0);Out.Write(0);return;}
        int stride=w*Samples;
        var buf=new int[stride*h*Samples]; var depth=new float[buf.Length];
        for(int i=0;i<depth.Length;i++) depth[i]=float.NegativeInfinity;
        for(int k=0;k<nf;k++)
        {
            int i=3*k, a=triangles[i]*3,b=triangles[i+1]*3,c=triangles[i+2]*3;
            float ux=v[b]-v[a],uy=v[a+1]-v[b+1],uz=v[b+2]-v[a+2];
            float vx=v[c]-v[a],vy=v[a+1]-v[c+1],vz=v[c+2]-v[a+2];
            float nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;
            face[i]=nx;face[i+1]=ny;face[i+2]=nz;
            if(smooth[k]!=0) for(int j=0;j<3;j++){int p=triangles[i+j]*3;normal[p]+=nx;normal[p+1]+=ny;normal[p+2]+=nz;}
        }
        for(int i=0;i<nv;i++){int j=i*3; float inv=1f/(float)Math.Sqrt(Math.Max(1e-20f,normal[j]*normal[j]+normal[j+1]*normal[j+1]+normal[j+2]*normal[j+2]));normal[j]*=inv;normal[j+1]*=inv;normal[j+2]*=inv;}
        for(int k=0;k<nf;k++)
        {
            int i=k*3,a=triangles[i]*3,b=triangles[i+1]*3,c=triangles[i+2]*3;
            float ax=(v[a]-l)*Samples,ay=(v[a+1]-top)*Samples;
            float bx=(v[b]-l)*Samples,by=(v[b+1]-top)*Samples;
            float cx=(v[c]-l)*Samples,cy=(v[c+1]-top)*Samples;
            float den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy);
            if(Math.Abs(den)<1e-7f) continue;
            float inv=1/den;
            int x0=Math.Max(0,(int)Math.Ceiling(Math.Min(ax,Math.Min(bx,cx))-.5f));
            int x1=Math.Min(stride-1,(int)Math.Floor(Math.Max(ax,Math.Max(bx,cx))-.5f));
            int y0=Math.Max(0,(int)Math.Ceiling(Math.Min(ay,Math.Min(by,cy))-.5f));
            int y1=Math.Min(h*Samples-1,(int)Math.Floor(Math.Max(ay,Math.Max(by,cy))-.5f));
            if(x1<x0||y1<y0)continue;
            int m=mat[k]*8;
            int color=smooth[k]!=0?0:Shade(m,face[i],face[i+1],face[i+2]);
            for(int y=y0;y<=y1;y++) for(int x=x0;x<=x1;x++)
            {
                float u=((by-cy)*(x+.5f-cx)+(cx-bx)*(y+.5f-cy))*inv;
                float bWeight=((cy-ay)*(x+.5f-cx)+(ax-cx)*(y+.5f-cy))*inv;
                float cWeight=1-u-bWeight;
                if(u<-.00001f||bWeight<-.00001f||cWeight<-.00001f) continue;
                float z=u*v[a+2]+bWeight*v[b+2]+cWeight*v[c+2];
                int at=y*stride+x;
                if(z<=depth[at]) continue;
                depth[at]=z;
                buf[at]=smooth[k]==0?color:Shade(m,
                    u*normal[a]+bWeight*normal[b]+cWeight*normal[c],
                    u*normal[a+1]+bWeight*normal[b+1]+cWeight*normal[c+1],
                    u*normal[a+2]+bWeight*normal[b+2]+cWeight*normal[c+2]);
            }
        }
        var bytes=new byte[w*h*4];
        for(int y=0;y<h;y++)for(int x=0;x<w;x++)
        {
            int red=0,green=0,blue=0,alpha=0;
            for(int dy=0;dy<Samples;dy++)for(int dx=0;dx<Samples;dx++)
            {
                int value=buf[(y*Samples+dy)*stride+x*Samples+dx], opacity=(int)((uint)value>>24);
                red+=(value&255)*opacity;green+=((value>>8)&255)*opacity;blue+=((value>>16)&255)*opacity;alpha+=opacity;
            }
            if(alpha==0)continue;
            int o=(y*w+x)*4;bytes[o]=(byte)(red/alpha);bytes[o+1]=(byte)(green/alpha);bytes[o+2]=(byte)(blue/alpha);bytes[o+3]=(byte)((alpha+2)/4);
        }
        Out.Write(l);Out.Write(top);Out.Write(w);Out.Write(h);Out.Write(bytes);
    }

    public static void Main()
    {
        for(int i=0;i<Gamma.Length;i++){double a=i/4095.0;Gamma[i]=(byte)Math.Round(255*(a<=.0031308?12.92*a:1.055*Math.Pow(a,1/2.4)-.055));}
        Materials=Floats(In.ReadInt32()*8);
        while(true){int count;try{count=In.ReadInt32();}catch(EndOfStreamException){break;}RenderLayer(count);Out.Flush();}
    }
}
