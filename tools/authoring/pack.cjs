const fs=require('fs'), cp=require('child_process'), crypto=require('crypto')
const textures=require('./textures.json')
const results=[]
const sha=(path,alg='sha256')=>crypto.createHash(alg).update(fs.readFileSync(path)).digest('hex')
const ff=(...args)=>cp.execFileSync('ffmpeg',['-y','-v','error',...args])
for (const [key,name] of Object.entries({wood:'wood_planks_grey',metal:'rusty_metal_03',rock:'rock_face_04'})) {
 const source=require('./'+name+'.json')
 const channels=['Diffuse','Rough','nor_gl'].map(channel=>{
 const file=name+'-'+channel+'.jpg', metadata=source[channel]['1k'].jpg
 if(sha(file,'md5')!==metadata.md5) throw Error(file)
 return {channel, url:metadata.url, sha256:sha(file)}
 })
 const color=key+'.png',normal=key+'_normal.png'
 ff('-i',name+'-Diffuse.jpg','-i',name+'-Rough.jpg','-filter_complex','[0:v]format=rgb24[base];[1:v]format=gray[rough];[base][rough]alphamerge,format=rgba','-frames:v','1',color)
 ff('-i',name+'-nor_gl.jpg','-pix_fmt','rgb24','-frames:v','1',normal)
 ff('-i',color,'-vf','format=rgb24,scale=256:256,loop=loop=3:size=1:start=0,tile=2x2','-frames:v','1',key+'_preview.png')
 results.push({name,origin:'sourced',license:'CC0-1.0',licenseUrl:'https://polyhaven.com/license',source:'https://polyhaven.com/a/'+name,authors:textures[name].authors,dimensionsMm:textures[name].dimensions,channels,preparation:'1K. Diffuse sRGB and unmodified grayscale surface roughness in linear alpha. Separate OpenGL +Y normal texture sampled as data. No premultiplication. Apply wetness in shader.',outputs:[color,normal].map(file=>({file,sha256:sha(file)}))})
 console.log(name,textures[name].dimensions)
 fs.writeFileSync('provenance.json',JSON.stringify(results,null,2))
}
ff('-i','wood_preview.png','-i','metal_preview.png','-i','rock_preview.png','-filter_complex','hstack=inputs=3,scale=1152:384','-frames:v','1','tiles.png')
