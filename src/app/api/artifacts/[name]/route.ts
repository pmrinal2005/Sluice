import {readFile} from 'node:fs/promises';
export async function GET(_:Request, {params}: {params: Promise<{name:string}>}){
 const {name}=await params;
 const file=name==='model.json'?'models/cascade-v1/model.json':name==='w1.jsonl.zst'?'corpora/w1.jsonl.zst':null;
 if(!file)return new Response(null,{status:404});
 return new Response(new Uint8Array(await readFile(file)),{headers:{'Content-Disposition':`attachment; filename="${name}"`,'Content-Type':'application/octet-stream'}})
}
