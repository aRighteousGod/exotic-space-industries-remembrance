using System.Numerics;
using System.Runtime.InteropServices;

// The input is a live NeXus witness in tile coordinates. Each sample projects
// one particle through the orthographic Cycles grain response. Optical depths
// add along the line of sight. Colors and bloom are accumulated in linear light.
static class GrainRender {
    const int Size = 1760, Density = 64, Small = Size/4;
    static readonly float[] Linear = Enumerable.Range(0,4097).Select(i => {
        float c = i/4096f;
        return c <= .04045f ? c/12.92f : MathF.Pow((c+.055f)/1.055f,2.4f);
    }).ToArray();
    static readonly ushort[] Display = Enumerable.Range(0,65536).Select(i => {
        float c = i/65535f;
        return (ushort)Math.Clamp(MathF.Round(65535*(c<=.0031308f ? 12.92f*c : 1.055f*MathF.Pow(c,1/2.4f)-.055f)),0,65535);
    }).ToArray();

    static float Color(Half x) => Linear[Math.Clamp((int)((float)x*4096+.5f),0,4096)];
    static ushort Encoded(float x) => Display[Math.Clamp((int)(x*65535+.5f),0,65535)];

    static void Deposit(ReadOnlySpan<Half> p, float[] kernel, Vector4[] field) {
        for (int i=0;i<p.Length;i+=9) {
            float r=(float)p[i+3]*Density;
            if (r<.018f) continue;
            float cx=Size*.5f+(float)p[i]*Density, cy=Size*.5f-(float)p[i+1]*Density;
            float vx=(float)p[i+7], vy=-(float)p[i+8], speed=MathF.Sqrt(vx*vx+vy*vy);
            float ux=speed>.001f ? vx/speed : 1, uy=speed>.001f ? vy/speed : 0;
            // The long axis follows the measured velocity over a short portion
            // of a tick. Limit streak length to preserve individual sparks.
            float minor=r+.55f, major=minor+MathF.Min(1.6f*r,speed*.16f);
            float coverage=1.65f*r*r/(minor*major);
            float invMajor=1/(major*major), invMinor=1/(minor*minor);
            float xx=ux*ux*invMajor+uy*uy*invMinor, yy=uy*uy*invMajor+ux*ux*invMinor;
            float xy=2*ux*uy*(invMajor-invMinor);
            var light=new Vector4(Color(p[i+4]),Color(p[i+5]),Color(p[i+6]),1)*coverage;
            int left=Math.Max(0,(int)MathF.Floor(cx-major)), right=Math.Min(Size-1,(int)(cx+major));
            int top=Math.Max(0,(int)MathF.Floor(cy-major)), bottom=Math.Min(Size-1,(int)(cy+major));
            for (int y=top;y<=bottom;y++) {
                float dy=y+.5f-cy, cross=xy*dy, yTerm=yy*dy*dy;
                for (int x=left;x<=right;x++) {
                    float dx=x+.5f-cx, d=dx*(xx*dx+cross)+yTerm;
                    if (d<1) field[y*Size+x]+=light*kernel[Math.Clamp((int)(d*1023),0,1023)];
                }
            }
        }
    }

    static Vector4[] Blur(Vector4[] data,float sigma,int radius) {
        float[] k=Enumerable.Range(-radius,2*radius+1).Select(i=>MathF.Exp(-.5f*i*i/(sigma*sigma))).ToArray();
        float sum=k.Sum();
        for(int i=0;i<k.Length;i++) k[i]/=sum;
        Vector4[] a=new Vector4[data.Length], b=new Vector4[data.Length];
        for(int y=0;y<Small;y++) for(int x=0;x<Small;x++) {
            Vector4 value=default;
            for(int j=Math.Max(-radius,-x);j<=Math.Min(radius,Small-1-x);j++) value+=data[y*Small+x+j]*k[j+radius];
            a[y*Small+x]=value;
        }
        for(int y=0;y<Small;y++) for(int x=0;x<Small;x++) {
            Vector4 value=default;
            for(int j=Math.Max(-radius,-y);j<=Math.Min(radius,Small-1-y);j++) value+=a[(y+j)*Small+x]*k[j+radius];
            b[y*Small+x]=value;
        }
        return b;
    }

    static void Frame(string source,string output,float[] kernel) {
        byte[] file=File.ReadAllBytes(source);
        if (file[0]!=0x93 || file[6]!=1) throw new InvalidDataException(source);
        int offset=10+BitConverter.ToUInt16(file,8);
        var particles=MemoryMarshal.Cast<byte,Half>(file.AsSpan(offset));
        if(particles.Length%9!=0) throw new InvalidDataException(source);
        ushort[] rgba=new ushort[Size*Size*4];
        if(particles.Length>0) {
            Vector4[] field=new Vector4[Size*Size], down=new Vector4[Small*Small];
            Deposit(particles,kernel,field);
            for(int y=0;y<Size;y++) for(int x=0;x<Size;x++) {
                int ix=y*Size+x;
                Vector4 v=field[ix];
                if(v.W<=0) continue;
                float depth=v.W, alpha=1-MathF.Exp(-depth);
                float heat=1+.10f*MathF.Log(1+depth);
                v*=alpha*heat/depth;
                v.W=alpha;
                field[ix]=v;
                down[(y/4)*Small+x/4]+=v*(1/16f);
            }
            Vector4[] near=Blur(down,1.05f,3), far=Blur(down,3.5f,10);
            for(int i=0;i<near.Length;i++) near[i]=.45f*near[i]+.19f*far[i];
            for(int y=0;y<Size;y++) for(int x=0;x<Size;x++) {
                int ix=y*Size+x;
                float fx=(x+.5f)*.25f-.5f, fy=(y+.5f)*.25f-.5f;
                int sx=Math.Clamp((int)MathF.Floor(fx),0,Small-2), sy=Math.Clamp((int)MathF.Floor(fy),0,Small-2);
                float tx=Math.Clamp(fx-sx,0,1), ty=Math.Clamp(fy-sy,0,1);
                Vector4 b=Vector4.Lerp(Vector4.Lerp(near[sy*Small+sx],near[sy*Small+sx+1],tx),
                    Vector4.Lerp(near[(sy+1)*Small+sx],near[(sy+1)*Small+sx+1],tx),ty);
                Vector4 v=field[ix];
                float halo=MathF.Min(1,MathF.Max(b.X,MathF.Max(b.Y,b.Z)));
                float alpha=v.W+(1-v.W)*halo;
                if(alpha<.0008f) continue;
                Vector4 rgb=(v+(1-v.W)*b)/alpha;
                // Reserve 16 pixels around the 864-pixel world-space radius.
                float dx=x+.5f-Size*.5f, dy=y+.5f-Size*.5f;
                float feather=Math.Clamp((876-MathF.Sqrt(dx*dx+dy*dy))/8,0,1);
                alpha*=feather*feather*(3-2*feather);
                if(alpha<.0008f) continue;
                rgba[4*ix]=Encoded(rgb.X); rgba[4*ix+1]=Encoded(rgb.Y); rgba[4*ix+2]=Encoded(rgb.Z);
                rgba[4*ix+3]=(ushort)Math.Clamp((int)(alpha*65535+.5f),0,65535);
            }
        }
        using var stream=File.Create(output);
        stream.Write(MemoryMarshal.AsBytes(rgba.AsSpan()));
    }

    static void Main(string[] args) {
        string input=args[0], output=args[1];
        int start=int.Parse(args[2]), end=int.Parse(args[3]);
        var kernel=MemoryMarshal.Cast<byte,float>(File.ReadAllBytes(args[4])).ToArray();
        if(kernel.Length!=1024 || kernel.Max()<.9f) throw new InvalidDataException("Invalid optical response.");
        Directory.CreateDirectory(output);
        for(int tick=start;tick<end;tick++)
            Frame(Path.Combine(input,$"{tick:000}.npy"),Path.Combine(output,$"{tick:000}.rgba"),kernel);
    }
}
