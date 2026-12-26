// npm i terser clean-css
const fs=require('fs'),T=require('terser'),C=require('clean-css');(async()=>{
let h=fs.readFileSync(process.argv[2],'utf8'),out='',last=0;
for(const m of h.matchAll(/<(style|script)>([\s\S]*?)<\/\1>/g)){
const body=m[1]=='style'?new C({level:1}).minify(m[2]).styles:(await T.minify(m[2],{compress:{passes:2},mangle:true,format:{ascii_only:false}})).code;
out+=h.slice(last,m.index).trim()+'<'+m[1]+'>'+body+'</'+m[1]+'>';last=m.index+m[0].length}
let r=out+h.slice(last).trim();
r=r.replace(/( (?:class|id|type|min|max|step|title|placeholder|accept|value|fill|width|height|viewBox|stroke-linecap|stroke-width|pathLength|x|y|r|alt|font-size|onclick|onchange|oninput))="([A-Za-z0-9_.-]+)"(?=[ >])/g,'$1=$2').replace(/(on(?:click|change|input)=)"([A-Za-z0-9_$]+\(\))"(?=[ >])/g,'$1$2').replace(/>\n+</g,'><');
process.stdout.write(r)})();
