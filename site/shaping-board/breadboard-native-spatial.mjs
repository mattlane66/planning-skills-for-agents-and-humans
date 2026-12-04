// Breadboard notation, independent of the constraint engine's visual styling.
// Geometry is a derived view; the canonical graph is the authority.
const escape=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const edgeKey=e=>[e.from,e.to,e.kind].join('|');
export function nativeBreadboard(graph,geometry){
  if(graph.err?.length)throw Error('Invalid canonical breadboard');
  if(!geometry||!Array.isArray(geometry.nodes)||!Array.isArray(geometry.edges))throw Error('Missing layout geometry');
  const by=new Map(geometry.nodes.map(n=>[n.id,n]));
  const keys=geometry.edges.map(edgeKey).sort();
  if(geometry.nodes.length!==graph.nodes.length||by.size!==graph.nodes.length||graph.nodes.some(n=>!by.has(n.id))||JSON.stringify(keys)!==JSON.stringify(graph.edges.map(edgeKey).sort()))throw Error('Layout geometry does not match canonical graph');
  for(const n of geometry.nodes)if(![n.x,n.y,n.w,n.h].every(Number.isFinite)||n.w<=0||n.h<=0)throw Error('Invalid node geometry');
  for(const e of geometry.edges)if(!Array.isArray(e.points)||e.points.length<2||e.points.some(p=>![p.x,p.y].every(Number.isFinite)))throw Error('Invalid wire geometry');
  // Render at natural world scale, not a fit-to-view miniature.
  const pad=40;
  const minX=Math.min(...geometry.nodes.map(n=>n.x-n.w/2),...geometry.edges.flatMap(e=>e.points.map(p=>p.x)));
  const minY=Math.min(...geometry.nodes.map(n=>n.y-n.h/2),...geometry.edges.flatMap(e=>e.points.map(p=>p.y)));
  const maxX=Math.max(...geometry.nodes.map(n=>n.x+n.w/2),...geometry.edges.flatMap(e=>e.points.map(p=>p.x)));
  const maxY=Math.max(...geometry.nodes.map(n=>n.y+n.h/2),...geometry.edges.flatMap(e=>e.points.map(p=>p.y)));
  const width=Math.ceil(maxX-minX+pad*2),height=Math.ceil(maxY-minY+pad*2);
  if(!Number.isFinite(width)||!Number.isFinite(height)||width>25000||height>25000)throw Error('Unbounded layout; use an explicit focused view');
  const x=v=>(v-minX+pad).toFixed(2),y=v=>(v-minY+pad).toFixed(2);
  const esc=escape;
  const dataKinds=new Set(['read','write','return','show']);
  const edges=geometry.edges.map(e=>{
    const d=e.points.map((p,i)=>(i?'L':'M')+x(p.x)+' '+y(p.y)).join(' ');
    const data=dataKinds.has(e.kind),branch=e.kind==='yes'||e.kind==='no';
    const color=data?'#64748b':branch?'#99501c':'#23354a';
    // Label typed wires without introducing an edge or changing its direction.
    const m=e.points[Math.floor(e.points.length/2)];
    return '<g class="wire '+(data?'data':'control')+'" data-from="'+esc(e.from)+'" data-to="'+esc(e.to)+'" data-kind="'+esc(e.kind)+'"><title>'+esc(e.from+' → '+e.to+' · '+e.kind)+'</title><path d="'+d+'" stroke="'+color+'" stroke-width="1.5" fill="none" '+(data?'stroke-dasharray="5 4" ':'')+'marker-end="url(#'+(data?'data-arrow':branch?'branch-arrow':'control-arrow')+')"/><text x="'+x(m.x)+'" y="'+y(m.y-5)+'" class="wire-label" fill="'+color+'" text-anchor="middle" paint-order="stroke" stroke="#fff" stroke-width="4" stroke-linejoin="round">'+esc(e.kind)+'</text></g>';
  }).join('');
  const nodes=graph.nodes.map(n=>{
    const r=by.get(n.id),left=r.x-r.w/2+5,top=r.y-r.h/2;
    const cls=n.kind;
    const place=cls==='place',ui=cls==='ui',store=cls==='store',decision=cls==='decision';
    const font=place?18:ui?15:14;
    const titleX=left,titleY=r.y+3;
    const titleWidth=Math.max(1,r.w-10);
    // White paper under the glyphs only, not a node box. The geometry's
    // reserved bounds remain invisible except for actual store boundaries.
    const boundary=store?'<rect x="'+x(r.x-r.w/2+2)+'" y="'+y(top+8)+'" width="'+(r.w-4).toFixed(2)+'" height="'+(r.h-16).toFixed(2)+'" rx="3" fill="white" stroke="#64748b" stroke-width="1" stroke-dasharray="3 3"/>':'';
    const underline=place?'<path class="place-rule" d="M'+x(left)+' '+y(titleY+6)+' H'+x(r.x+r.w/2-5)+'" stroke="#172c43" stroke-width="2.2"/>':'';
    const fill=place?'#172c43':ui?'#152b40':decision?'#99501c':'#58636e';
    return '<g class="element '+cls+'" data-id="'+esc(n.id)+'" data-kind="'+esc(cls)+'" data-parent="'+esc(n.parent||'')+'"><title>'+esc(n.id+' · '+n.title+' — '+n.detail)+'</title>'+boundary+'<text class="identifier" x="'+x(titleX)+'" y="'+y(titleY-16)+'" fill="'+fill+'">'+esc(n.id+(decision?' · decision':''))+'</text><text class="title" x="'+x(titleX)+'" y="'+y(titleY)+'" fill="'+fill+'" font-size="'+font+'" font-weight="'+(place?'700':ui?'550':'450')+'" data-width="'+titleWidth.toFixed(2)+'" paint-order="stroke" stroke="#fff" stroke-width="3" stroke-linejoin="round">'+esc(n.title)+'</text>'+underline+'</g>';
  }).join('');
  return '<svg class="native-breadboard" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="bb-title bb-desc" width="'+width+'" height="'+height+'" viewBox="0 0 '+width+' '+height+'"><title id="bb-title">Breadboard spatial projection</title><desc id="bb-desc">Places are underlined headings, affordances are text, stores have dashed boundaries. Solid wires carry behavior; dashed wires carry data or visible consequences. Canonical node and wire tables follow the diagram.</desc><style>.native-breadboard{background:white;font-family:system-ui,sans-serif}.identifier{font-size:10px;font-weight:600;letter-spacing:.25px}.wire-label{font-size:10px}.element{cursor:default}</style><defs>'+[['control-arrow','#23354a'],['data-arrow','#64748b'],['branch-arrow','#99501c']].map(([id,fill])=>'<marker id="'+id+'" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0 0 L6 3 L0 6 Z" fill="'+fill+'"/></marker>').join('')+'</defs>'+edges+nodes+'</svg>';
}
export function nativePage(graph,geometry,scope=null){
  const svg=nativeBreadboard(graph,geometry);
  const rows=graph.nodes.map(n=>'<tr>'+[n.id,n.kind,n.title,n.detail,n.system,n.parent||'—'].map(v=>'<td>'+escape(v)+'</td>').join('')+'</tr>').join('');
  const wires=graph.edges.map(e=>'<tr>'+[e.from,e.kind,e.to].map(v=>'<td>'+escape(v)+'</td>').join('')+'</tr>').join('');
  const heading=scope?.name??'Breadboard';
  const scopeText=scope?'Focused view · '+scope.summary+' Omits '+scope.omittedNodes+' nodes and '+scope.omittedWires+' wires from the full model.':'Full canonical model projection.';
  return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>'+escape(heading)+'</title><style>body{margin:24px;color:#172c43;font:14px system-ui,sans-serif}h1{font-size:22px;margin:0 0 8px}p{margin:6px 0 12px}.canvas{overflow:auto;max-width:100%;border:1px solid #e1e6eb;max-height:82vh}.legend{font-size:12px;color:#566578}h2{font-size:16px}table{border-collapse:collapse;font-size:13px;width:100%}td,th{padding:7px;border-bottom:1px solid #e5e7eb;text-align:left}section{overflow:auto}</style><h1>'+escape(heading)+'</h1><p>'+escape(scopeText)+'</p><p class="legend">Underlined = place · unboxed = affordance · dashed boundary = store · solid wire = control · dashed wire = data / consequence</p><div class="canvas" tabindex="0" aria-label="Scrollable breadboard">'+svg+'</div><section><h2>Node details in this view</h2><table><thead><tr><th>ID</th><th>Kind</th><th>Title</th><th>Detail</th><th>System</th><th>Parent</th></tr></thead><tbody>'+rows+'</tbody></table><h2>Canonical wires in this view</h2><table><thead><tr><th>From</th><th>Relationship</th><th>To</th></tr></thead><tbody>'+wires+'</tbody></table></section></html>';
}
