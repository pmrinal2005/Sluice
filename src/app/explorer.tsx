'use client';
import {useEffect,useState,useRef} from 'react';
import {Network,Database,Boxes,RadioTower,Search,Download,ShieldCheck,Globe,Layers,FileCode2,Split,Terminal,ClipboardCheck,BookOpen,History,Container,Waypoints,BrainCircuit,Bot,Activity,PanelsTopLeft,Minus,Plus,Maximize,Scan,ArrowRight,ArrowLeft,ChevronRight,Copy,Check,Box,X,PanelRight,Keyboard,Hash,ExternalLink,Minimize,Braces,MousePointer2,CircleHelp,Table2} from 'lucide-react';
import graph from '../../architecture.lock.json';
import corpus from '../../corpora/w1.card.json';
import model from '../../models/cascade-v1/card.json';
import providers from '../../providers.json';
import deck from '../../prices.json';

const colors=['#45efd0','#62acff','#b58aff','#ffb55b'];
const groups=['Core pipeline','Infrastructure','AI Hub','Operations'];
const names=['Ingress','Sluice Core','Prompt IR','Router','Policy Engine','Executor','Verifier','Ledger','Replay Simulator','Postgres','Redis','Blob Storage','AutoRoute','Models','Triage Agent','Cloud AI Ops','Studio Canvas'];
const icons=[Globe,Layers,FileCode2,Split,ShieldCheck,Terminal,ClipboardCheck,BookOpen,History,Database,Layers,Container,Waypoints,BrainCircuit,Bot,Activity,PanelsTopLeft];
const group=[1,0,0,0,0,0,0,0,3,1,1,1,2,2,2,3,3];
const desc=['Receives HTTPS traffic at the public boundary and forwards it to Sluice Core.','Coordinates the six deterministic pipeline stages, from prompt parsing to ledger commitment.','Segments prompts, redacts sensitive data and derives canonical request keys.','Selects a model tier or cascade using estimated quality, token cost and latency.','Evaluates contract transitions and policy rules before execution. Binds tool permissions to the current DFA state.','Coordinates provider requests, coalesces duplicates and applies rate limits.','Checks schema, completeness and consistency before rehydrating redacted values.','Commits decisions to a hash chain and publishes proof anchors and telemetry.','Replays seeded workloads through the core for comparative evaluation.','Stores versioned routing policies, contracts, request ledger entries and evidence metadata.','Holds short-lived routing state, rate counters, memo entries and compiled contracts.','Stores evidence bundles, archived traces and daily Merkle anchors.','Routes admitted requests to a configured model provider.','Groups three provider tiers with distinct output caps and list-price equivalents.','Proposes narrower plans for hard cases only. Limited to 0.1% of tool calls.','Receives operational metrics, structured events and drift alerts from the ledger.','Reads the public architecture snapshot to render nodes and their directed connections.'];
const xy=[[292,114],[500,114],[86,300],[261,300],[436,300],[611,300],[786,300],[961,300],[779,114],[78,498],[227,498],[822,498],[524,498],[673,498],[376,498],[971,498],[86,114]];
const paths=['M340 114H447','M500 181V195Q500 212 483 212H103Q86 212 86 229V239',...xy.slice(2,7).map(([x])=>`M${x+49} 300h75`),'M86 367V388Q86 400 98 400H194Q206 400 206 412V465','M245 367V420Q245 430 235 430H231Q227 430 227 442V458','M420 367V406Q420 418 408 418H260Q248 418 248 430V466','M927 362V427Q927 439 915 439H288Q277 439 277 451V474','M277 367V377Q277 386 268 386H89Q78 386 78 397V459','M436 367V370Q436 378 428 378H65Q54 378 54 389V467','M910 362V442Q910 455 897 455H133Q117 455 117 471V479','M946 367V390Q946 401 935 401H833Q822 401 822 412V459','M611 367V393Q611 405 599 405H536Q524 405 524 417V459','M573 498H621','M452 367V388Q452 398 442 398H386Q376 398 376 408V459','M730 114H553','M828 114H944Q961 114 961 131V239','M978 367V458','M135 114H239'];
const links=graph.edges.map((e,i)=>({a:graph.nodes.indexOf(e.source),b:graph.nodes.indexOf(e.target),label:e.label,path:paths[i]}));
const tabs=['Architecture','Corpus','Models','Providers'];
const tabIcons=[Network,Database,Boxes,RadioTower];
const downloads=['/.well-known/architecture.json','/api/artifacts/w1.jsonl.zst','/api/artifacts/model.json'];
function Logo(){return <svg width="34" height="34" viewBox="0 0 36 36" fill="currentColor"><path d="M2 12 10 3h24l-8 9Z"/><path opacity=".82" d="M2 23l8-9h24l-8 9Z"/><path opacity=".58" d="M2 34l8-9h24l-8 9Z"/></svg>}
function Node({i,selected,onSelect}:{i:number,selected:boolean,onSelect:()=>void}){
 const c=colors[group[i]],Icon=icons[i];const [x,y]=xy[i];
 return <g className={'node '+(selected?'selected':'')} transform={`translate(${x},${y})`} style={{color:c}} role="button" aria-label={names[i]} tabIndex={0} onKeyDown={e=>{if(e.key==='Enter')onSelect()}} onClick={onSelect}>
 <ellipse rx="82" ry="58" fill={`url(#glow${group[i]})`} opacity={selected?1:.52}/>
 {selected&&<path d="M-59 0V-33Q-59-44-48-44H-35M35-44H48Q59-44 59-33V-20M-59 19V29Q-59 40-48 40H-35M35 40H48Q59 40 59 29V19" stroke={c} strokeWidth="2" fill="none"/>}
 <g className="stack">{[13,6,-1].map((v,j)=><g key={v} transform={`translate(0,${v})`}>
 <path d="M-43 -6V-1Q-43 3-37 6L-7 21Q0 24 7 21L37 6Q43 3 43-1V-6Z" fill="#08111f" stroke={c} strokeOpacity={j===2?1:.58}/>
 <path d="M-40 -9L-6-26Q0-29 6-26L40-9Q47-5 40-1L6 16Q0 19-6 16L-40-1Q-47-5-40-9Z" fill={`url(#face${group[i]})`} stroke={c} strokeWidth="1.45" strokeOpacity={j===2?1:.7}/>
 {j===2&&<path d="M-34-5 0-22 34-5 0 12Z" stroke={c} opacity=".32" fill="none"/>}
 </g>)}<Icon x={-17} y={-30} size={34} strokeWidth={1.95} className="glyph" color={c}/></g>
 <text textAnchor="middle" y="58" fill={selected?c:'#ecf3ff'} fontSize="16" fontWeight="600">{names[i]}</text>
 {i>=2&&i<=7&&<text textAnchor="middle" y="-46" fill={c} fontFamily="monospace" fontSize="13" letterSpacing="1">S{i-2}</text>}
 </g>
}
function Canvas({active,select}:{active:number,select:(n:number)=>void}){
 const [zoom,z]=useState(100),[pan,p]=useState([0,0]),[full,f]=useState(false);const drag=useRef<number[]|null>(null);
 const reset=()=>{p([0,0]);z(100)};
 useEffect(()=>{const key=(e:KeyboardEvent)=>{if(e.key==='Escape')f(false)};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[]);
 return <section className={'canvas '+(full?'full':'')}>
 <div className="legend">{groups.map((g,i)=><span key={g}><i style={{background:colors[i]}}/>{g}</span>)}</div>
 <button title={full?'Exit fullscreen':'Fullscreen'} className="square expand" onClick={()=>f(!full)}>{full?<Minimize/>:<Maximize/>}</button>
 <div className="stage" onPointerDown={e=>{if((e.target as Element).closest('.node'))return;drag.current=[e.clientX-pan[0],e.clientY-pan[1]];e.currentTarget.setPointerCapture(e.pointerId)}} onPointerMove={e=>{if(drag.current)p([e.clientX-drag.current[0],e.clientY-drag.current[1]])}} onPointerUp={()=>drag.current=null} onPointerCancel={()=>drag.current=null} onWheel={e=>{if(e.ctrlKey||e.metaKey)z(Math.max(50,Math.min(220,zoom-Math.sign(e.deltaY)*10)))}}>
 <svg viewBox="0 0 1050 600" style={{transform:`translate(${pan[0]}px,${pan[1]}px) scale(${zoom/100})`}}>
 <defs>{colors.map((c,i)=><g key={c}><linearGradient id={'face'+i} x2=".2" y2="1"><stop stopColor="#0a121f"/><stop offset="1" stopColor={c} stopOpacity=".48"/></linearGradient><radialGradient id={'glow'+i}><stop stopColor={c} stopOpacity=".48"/><stop offset="1" stopColor={c} stopOpacity="0"/></radialGradient><marker id={'arrow'+i} markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3 0 6Z" fill={c}/></marker></g>)}</defs>
 {links.map(({a,b,path,label},i)=>{const color=i===21?3:i===0?1:group[b];const bright=active===a||active===b;return <g key={i}><title>{names[a]} → {names[b]} {label}</title><path d={path} fill="none" stroke={colors[color]} strokeWidth={bright?2:1.55} strokeOpacity={bright?.96:.62} strokeDasharray={label?'6 5':undefined} markerEnd={`url(#arrow${color})`}/><circle r={bright?3:2.2} fill={colors[color]}><animateMotion dur={`${3+i%5}s`} repeatCount="indefinite" path={path} begin={`-${i*.66}s`}/></circle></g>})}
 {names.map((n,i)=><Node key={n} i={i} selected={active===i} onSelect={()=>{select(i);if(full)f(false)}}/>)}
 </svg></div>
 <div className="zoom"><button title="Zoom out" onClick={()=>z(Math.max(50,zoom-10))}><Minus/></button><button title="Reset zoom" onClick={reset}>{zoom}%</button><button title="Zoom in" onClick={()=>z(Math.min(220,zoom+10))}><Plus/></button><button title="Fit graph" onClick={reset}><Scan/></button></div><small className="pan"><MousePointer2/>Drag to pan</small>
 </section>
}
function Inspector({active:i,select,open}:{active:number,select:(i:number)=>void,open:()=>void}){
 const Icon=icons[i],c=colors[group[i]],edges=links.filter(e=>e.a===i||e.b===i).sort((a,b)=>Number(a.a===i)-Number(b.a===i));
 return <aside><h3><PanelRight/>Node inspector</h3><div className="details"><div className="identity"><div className="bigIcon" style={{color:c,background:c+'12',borderColor:c+'50'}}><Icon/></div><div><h2>{names[i]}{i>=2&&i<=7&&<code>S{i-2}</code>}</h2><span style={{color:c}}>{groups[group[i]]}</span></div></div><p>{desc[i]}</p></div>
 <div className="connections"><h4>Connections <b>{edges.length}</b></h4>{edges.map(e=>{const out=e.a===i,j=out?e.b:e.a,I=icons[j];return <button key={j} title={e.label||graph.nodes[j]} onClick={()=>select(j)}>{out?<ArrowRight/>:<ArrowLeft/>}<I style={{color:colors[group[j]]}}/>{names[j]}<ChevronRight/></button>})}</div>
 <button className="bindings" onClick={open}><Braces/>View node JSON<ChevronRight/></button></aside>
}
function Artifacts({tab}:{tab:number}){
 const [tier,set]=useState<'T1'|'T2'|'T3'>('T1');
 if(tab===3)return <section className="sheet"><h2>Model tiers</h2><p>Deck E1 · List-price equivalent per million tokens. Provider availability is unverified.</p><div className="pills">{(['T1','T2','T3'] as const).map(t=><button key={t} className={tier===t?'on':''} onClick={()=>set(t)}>{t}</button>)}</div><h2>{providers[tier].model}</h2><dl>{Object.entries({...providers[tier],input:'$'+deck[tier].in.toFixed(2),output:'$'+deck[tier].out.toFixed(2)}).map(([k,v])=><div key={k}><dt>{k.replaceAll('_',' ')}</dt><dd>{v??'Unverified'}</dd></div>)}</dl></section>;
 const isModel=tab===2;
 return <section className="sheet"><h2>{isModel?'Cascade v1':'W1 synthetic corpus'}</h2><p>{isModel?'Two LightGBM heads · Synthetic holdout metrics · Isotonic calibration':'Deterministic workload · Seed 42 · Exact duplicates exclude the inert request ID'}</p><div className="stats">{Object.entries(isModel?{Rows:model.rows,Features:model.features,'Trees per head':model.trees,'Max depth':model.depth}:{Requests:corpus.requests,Skeletons:corpus.skeletons,Duplicates:corpus.duplicates,'Compressed bytes':corpus.bytes}).map(([k,v])=><div key={k}>{k}<strong>{v.toLocaleString('en-US')}</strong></div>)}</div>
 {isModel?<table><thead><tr>{['Head','AUC','ECE','Brier','Coverage'].map(k=><th key={k}>{k}</th>)}</tr></thead><tbody>{model.heads.map((h,i)=><tr key={i}><td>T{i+1}</td>{Object.values(h).map(v=><td key={v}>{v.toFixed(4)}</td>)}</tr>)}</tbody></table>:Object.entries(corpus.mix).map(([k,v],i)=><div className="bar" key={k}>{k}<div><div style={{width:v/1000+'%',background:colors[i]}}/></div>{v/1000}%</div>)}<p className="hash">SHA-256 · {isModel?model.sha256:corpus.sha256}</p></section>
}
export default function Explorer({valid,online}:{valid:boolean,online:boolean}){
 const [tab,t]=useState(0),[active,a]=useState(4),[q,query]=useState(''),[search,s]=useState(false),[modal,m]=useState(''),[copied,copy]=useState(false);
 const field=useRef<HTMLInputElement>(null);
 useEffect(()=>{const key=(e:KeyboardEvent)=>{if(e.key==='Escape'){m('');s(false);field.current?.blur()}if(e.key==='/'&&document.activeElement!==field.current){e.preventDefault();field.current?.focus()}};window.addEventListener('keydown',key);return()=>window.removeEventListener('keydown',key)},[]);
 const results=names.map((n,i)=>({n,i})).filter(({n,i})=>(n+' '+graph.nodes[i]).toLowerCase().includes(q.toLowerCase()));
 function select(i:number){a(i);s(false);query('');field.current?.blur()}
 return <><header><div className="brand"><Logo/>Sluice<code>v2</code></div><nav>{tabs.map((label,i)=>{const Icon=tabIcons[i];return <button key={label} className={tab===i?'active':''} onClick={()=>{t(i);query('')}}><Icon/>{label}</button>})}</nav><div className="right"><span><i style={{background:online?'#4de4a5':'orange'}}/>{online?'Database online':'Database offline'}</span><button onClick={()=>m('Explorer guide')} title="Explorer guide"><CircleHelp/></button></div></header>
 <main><div className="top"><div><h1>{['System architecture','Corpus explorer','Routing models','Provider registry'][tab]}</h1>{!tab&&<div className="meta"><span><Box/>17 nodes</span><span><Waypoints/>22 edges</span><span className={valid?'ok':''}><ShieldCheck/>{valid?'Hash verified':'Hash mismatch'}</span></div>}</div>
 <div className="tools">{!tab&&<div className="search"><Search/><input ref={field} value={q} onChange={e=>{query(e.target.value);s(true)}} onFocus={()=>s(true)} onBlur={()=>s(false)} placeholder="Find a node..." onKeyDown={e=>{if(e.key==='Enter'&&results.length)select(results[0].i)}}/><kbd>/</kbd>{search&&<div className="results" onMouseDown={e=>e.preventDefault()}>{results.map(({n,i})=><button key={n} onClick={()=>select(i)}><i style={{background:colors[group[i]]}}/>{n}</button>)}{!results.length&&<p>No matching nodes</p>}</div>}</div>}
 {tab<3&&<a className="export" href={downloads[tab]} download><Download/>{['Export JSON','Download W1','Download model'][tab]}</a>}</div></div>
 {tab?<Artifacts tab={tab}/>:<><div className="workspace"><Canvas active={active} select={select}/><Inspector active={active} select={select} open={()=>m('Node JSON')}/></div>
 <footer><button onClick={async()=>{await navigator.clipboard.writeText(graph.arch_hash);copy(true);setTimeout(()=>copy(false),1600)}}><Hash/>Architecture hash <code>{graph.arch_hash.slice(0,12)}…{graph.arch_hash.slice(-6)}</code>{copied?<Check/>:<Copy/>}</button><button onClick={()=>m('Route bindings')}><Table2/>{Object.keys(graph.bindings).length} route bindings<ChevronRight/></button></footer></>}
 </main>
 {modal&&<div className="back" onClick={()=>m('')}><section className="modal" role="dialog" aria-modal onClick={e=>e.stopPropagation()}><h2>{modal}<button onClick={()=>m('')} aria-label="Close"><X/></button></h2>{modal==='Node JSON'?<pre>{JSON.stringify({node:graph.nodes[active],group:groups[group[active]],edges:graph.edges.filter(e=>[e.target,e.source].includes(graph.nodes[active])),routes:Object.entries(graph.bindings).filter(([,v])=>(v as string[]).includes(graph.nodes[active])).map(([k])=>k)},null,2)}</pre>:modal==='Route bindings'?<><p>Planned store and outbound dependencies, not a list of live endpoints.</p>{Object.entries(graph.bindings).map(([k,v])=><div className="route" key={k}>{k}<p>{v.join(' · ')||'No dependencies'}</p></div>)}</>:<><p>Explore the Sluice v2 reference architecture. The topology describes the design, not live traffic. Hash verification checks the snapshot against its embedded SHA-256.</p><p>Click a node to inspect its direct connections. Arrows show direction. Dashed lines indicate labeled links. Drag the background to pan or use the zoom controls.</p><p><Keyboard/> Press / to search and Esc to dismiss a panel.</p><a href={downloads[0]} target="_blank">Open architecture JSON <ExternalLink/></a></>}</section></div>}</>
}
