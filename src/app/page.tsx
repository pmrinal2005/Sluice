import {db} from '@/db';
import {sql} from 'drizzle-orm';
import {createHash} from 'node:crypto';
import graph from '../../architecture.lock.json';
import Console from '../../web/Console';
export const dynamic='force-dynamic';
export default async function Page(){
 const online=await db.execute(sql`select 1`).then(()=>true,()=>false);
 const {arch_hash,...content}=graph;
 const canonical=JSON.stringify(content,(_,v)=>v&&typeof v==='object'&&!Array.isArray(v)?Object.fromEntries(Object.entries(v).sort(([a],[b])=>a<b?-1:a>b?1:0)):v);
 const valid=createHash('sha256').update(canonical).digest('hex')===arch_hash;
 return <Console online={online} valid={valid}/>;
}
