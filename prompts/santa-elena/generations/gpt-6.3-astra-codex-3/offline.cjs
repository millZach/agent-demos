// Run from the generation folder with esbuild available to Node.
const esbuild=require('esbuild'),fs=require('node:fs'),path=require('node:path')
const film=path.join(__dirname,'film')
function embed(name){
  let ext=name.split('.').pop(),mime={bin:'application/octet-stream',mp3:'audio/mpeg',jpg:'image/jpeg',png:'image/png'}[ext]
  return 'data:'+mime+';base64,'+fs.readFileSync(path.join(film,name)).toString('base64')
}
async function pack(){
  const {outputFiles}=await esbuild.build({
    tsconfigRaw:{},entryPoints:[path.join(film,'player.js')],bundle:true,minify:true,write:false,format:'iife',
    plugins:[{name:'inline-assets',setup(ctx){
      ctx.onLoad({filter:/(player|world|atelier)\.js$/},obj=>{
        let src=fs.readFileSync(obj.path,'utf8')
        src=src.replace("new URL('./score.mp3',import.meta.url)",()=>JSON.stringify(embed('score.mp3')))
          .replace("new URL('./vessel.bin',import.meta.url)",()=>JSON.stringify(embed('vessel.bin')))
          .replace("new URL('./vapor.bin',import.meta.url)",()=>JSON.stringify(embed('vapor.bin')))
          .replace('new URL(path,import.meta.url).href','path')
          .replace(/'\.\/([a-z]+\.(?:png|jpg))'/g,(_,file)=>JSON.stringify(embed(file)))
        return {contents:src,loader:'js'}
      })
    }}]
  })
  let page=fs.readFileSync(path.join(film,'index.html'),'utf8')
   .replace('<link rel="license" href="./vendor/LICENSE-three.txt">\n','')
   .replace('./poster.jpg',()=>embed('poster.jpg'))
   .replace('<script type="module" src="./player.js"></script>',()=>'<script>'+outputFiles[0].text+'</script>')
  page+='\n<!--\n'+fs.readFileSync(path.join(film,'vendor','LICENSE-three.txt'),'utf8')+'\n-->\n'
  fs.writeFileSync(path.join(__dirname,'Santa Elena.html'),page)
}
pack().catch(err=>{console.error(err);process.exitCode=1})
