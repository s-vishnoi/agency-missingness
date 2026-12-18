'use strict';
const el = id => document.getElementById(id);
const city = el('city'), year = el('year'), plot = el('plot');
const format = x => x.toLocaleString('en-US');
const years = Array.from({length:41}, (_,i) => i+1980);
let metros;
function render() {
  el("scenarios").href = "trends.html?msa=" + city.value + "&year=" + year.value;
  const series = metros[city.value].years;
  document.querySelector("h2").textContent = metros[city.value].name + " · Estimated missing arrests";
  const r = series[year.value];
  const w = Math.max(280, plot.clientWidth), h = 260, left = 48;
  const step = (w-left-14)/41, x = i => left+(i+.5)*step;
  const peak = Math.max(4,...Object.values(series).map(d=>d.missing[4]));
  const unit = 10**Math.floor(Math.log10(peak/4));
  const top = Math.ceil(peak/4/unit)*unit*4;
  const y = n => h-230*n/top;
  let svg = '<svg role="img" aria-label="Annual estimated missing arrests, 1980 to 2020" viewBox="0 0 '+w+' 298">';
  svg += '<rect fill="#fdf0df" x="'+(left+(year.value-1980)*step)+'" width="'+step+'" y="12" height="257"/>';
  for(let j=0;j<=4;j++){
    const n=top*j/4;
    svg += '<path stroke="#dae3e3" d="M'+left+' '+y(n)+'H'+(w-10)+'"/><text text-anchor="end" x="44" y="'+(y(n)+4)+'">'+format(n)+'</text>';
  }
  years.forEach((t,i)=>{
    const a=series[t], p=x(i), b=step*.67;
    const empty=!a || (!a.modeled && a.expected>a.observed);
    if(empty) svg+='<rect fill="#d7dfe1" x="'+(p-b/2)+'" width="'+b+'" y="249" height="11"/>';
    else {
      const [lo,,m,,hi]=a.missing;
      svg+='<rect fill="#12665e" x="'+(p-b/2)+'" width="'+b+'" y="'+Math.min(h-2,y(m))+'" height="'+Math.max(2,h-y(m))+'"/>';
      if(a.modeled) svg+='<path stroke="#d16b30" stroke-width="2" d="M'+p+' '+y(hi)+'V'+y(lo)+'m-2 0h4M'+(p-2)+' '+y(hi)+'h4"/>';
    }
    if(i%(w<520?10:5)===0) svg+='<text x="'+p+'" y="284" text-anchor="middle">'+t+'</text>';
    svg+='<rect x="'+(p-step/2)+'" width="'+step+'" height="290" fill="transparent"><title>'+t+' · '+(empty?'No estimate':format(a.missing[2])+' estimated missing')+'</title></rect>';
  });
  plot.innerHTML=svg+'</svg>';
  plot.onclick=e=>{
    const i=Math.floor(((e.clientX-plot.getBoundingClientRect().left)*w/plot.clientWidth-left)/step);
    if(years[i]) {year.value=years[i];render();}
  };
  el('date').textContent=year.value+'  /  ALL OFFENSES';
  el('number').textContent='—';
  el('stats').textContent='No records for this metro-year.';
  if(!r) return;
  const [lo,l,m,u,hi]=r.missing, gaps=r.expected-r.observed;
  const available=r.modeled>0 || gaps===0;
  if(available) el('number').textContent=format(m);
  el('stats').innerHTML=(r.modeled ?
    '<p>estimated missing arrests</p><strong>'+format(lo)+'–'+format(hi)+'</strong><p>95% interval · 50% interval '+format(l)+'–'+format(u)+'</p>' :
    '<p>'+(gaps?'Only sparse reporting gaps. No estimate.':'No missing months among represented agencies.')+'</p>')+
    '<strong>'+format(r.reported)+'</strong><p>recorded arrests</p>'+
    (available?'<strong>'+format(r.reported+m)+'</strong><p>estimated total arrests</p>':'')+
    '<strong>'+format(gaps)+' of '+format(r.expected)+'</strong><p>agency-months without records<br>'+format(r.modeled)+' modeled · '+format(gaps-r.modeled)+' unmodeled</p>';
}
fetch('metros.json').then(r=>r.json()).then(data=>{
  metros=data;
  for(const [id,d] of Object.entries(data).sort((a,b)=>a[1].name.localeCompare(b[1].name))) city.add(new Option(d.name,id));
  for(const y of years) year.add(new Option(y,y));
  city.value='0640';year.value=2020;
  city.onchange=year.onchange=render;
  new ResizeObserver(render).observe(plot);
  render();
}).catch(()=>{plot.textContent='Unable to load metro data. Reload the page to retry.';});
