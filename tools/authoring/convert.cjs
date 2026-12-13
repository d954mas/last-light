const fs = require('fs'), cp = require('child_process')
function ff(args, input){return cp.execFileSync('ffmpeg',['-loglevel','error','-y',...args],{input,maxBuffer: 130*1024*1024})}
function convert(file,w,output) {
const h=w/4, n=h*w
const data=ff(['-i', file,'-vf','crop=iw:ih/2:0:0','-f','rawvideo','-pix_fmt','gbrpf32le','-'])
const f=new Float32Array(data.buffer,data.byteOffset,3*n)
const luma=new Float32Array(n);for(let i=0;i<n;i++) luma[i]=Math.log2(f[i]*.7152+f[n+i]*.0722+f[n*2+i]*.2126+.0000001)
const sorted=luma.slice().sort(), lo=sorted[Math.round(n*.005)], hi=sorted[Math.round(n*.995)]
console.log(file,lo,hi)
const rgb=Buffer.alloc(n*3)
for(let i=0;i<n;i++){
 const t=Math.max(0,Math.min(1,(luma[i]-lo)/(hi-lo)))
 for(let c=0;c<3;c++)rgb[i*3+c]=Math.round(t*255)
}
ff(['-f','rawvideo','-s',w+'x'+h,'-pix_fmt','rgb24','-i','-',output],rgb)
}
if(process.argv[2])convert(process.argv[2],4096,'sky.png')
else {const list=fs.readdirSync('.').filter(x=>x.endsWith('.hdr'));list.forEach((x,i)=>convert(x,1024,'test'+i+'.png')); ff(['-i','test%d.png','-vf','tile=1x5,scale=780:-1','-frames:v','1','compare.png'])}
