'use strict';
const $ = id => document.getElementById(id);
const put = (id, markup) => $(id).insertAdjacentHTML('beforeend', markup);
const move = (id, x, y = 0, tail = '') => $(id).setAttribute('transform', 'translate(' + x + ' ' + y + ') ' + tail);
const use = (id,x,y,s=1,color='white') => '<use href="#'+id+'" transform="translate('+x+' '+y+') scale('+s+')" color="'+color+'" fill="'+color+'"/>';
const candy = ['#ff85b4','#ffe694','#7af2df','#b3acff','#ffa283','#ffb8e3'];
const names = ['Pip','Mochi','Bean','Miso','Boba'];
const rail = i => 201 + 50 * i;
const chute = 106, home = 250, floor = 536;

// Draw the bulbs and the raised lettering in layers so adjacent letters share an outline.
for(let i=0;i<20;i++) for(const y of [24,154]) put('lights',use('bulb',65+31*i,y,.91));
const letters = {
  C:'M39 5C2 -16 -12 64 39 48', L:'M4 1V51H37', A:'M0 50L19 0L39 50M9 35H29',
  W:'M0 1L11 51L25 20L40 51L50 1', U:'M1 0V32C1 60 39 60 39 32V0',
  B:'M3 51V1H18C42 1 43 23 19 24H4H22C48 24 48 51 18 51Z'
};
for(const [width,dy,shade] of [[35,7,'#23103d'],[31,5,'#bc3d74'],[29,0,'#2c1244'],[21,0,'#fff5da'],[14,0,null]]){
  [...'CLAWCLUB'].forEach((letter,i)=>{
    const x = [121,178,229,285,369,425,480,539][i];
    const y = [66,62,61,57,57,60,61,66][i];
    const tilt = [-8,2,-5,-3,6,-5,4,8][i];
    put('logo','<path transform="translate('+x+' '+(y+dy)+') rotate('+tilt+' 20 25)" d="'+letters[letter]+
      '" stroke="'+(shade || (i<4?'#ffcd55':'#5ee9d3'))+'" stroke-width="'+width+'" fill="none"/>');
  });
}
for(let i=0;i<9;i++) put('rail','<circle cx="'+rail(i)+'" cy="197" r="3" fill="#382360"/>');
for(let i=0;i<49;i++) put('stars',use('spark',68+(i*113)%575,219+(i*i*31+17*i)%285,.24+(i%6)/10,i%3?'#ffe6c3':'#82f8ee'));
for(let row=0; row<3; row++) for(let i=0; i<15; i++){
  const y = 560 + 37*row + Math.sin(i*17+row)*11;
  put('back-pile',use('ball',171+i*38+row%2*17,y,1.14,candy[(3*row+5*i)%6]));
}
for(let i=0;i<15;i++) put('front-pile',use('ball',178+36*i,593+Math.sin(i*19.7)*7,.98,candy[(i*5+4)%6]));
for(let i=0;i<15;i++) put('front-pile',use('ball',168+39*i,652+Math.sin(i)*6,1.15,candy[(i*7+1)%6]));

// Five original plushies. The body hangs from the claw by the top of the head.
function toy(i){
  const color=['#ffd05a','#ff9fc6','#84e1a3','#ffad72','#c4afff'][i];
  const ears=[
    '<path d="M-9 -32Q-22 -63 1 -47Q14 -61 11 -33"/>',
    '<ellipse cx="-21" cy="-39" rx="12" ry="27" transform="rotate(-13 -21 -39)"/><ellipse cx="21" cy="-39" rx="12" ry="27" transform="rotate(13 21 -39)"/><path d="M-22 -42l-3 -12M22 -42l3 -12" stroke="#fd659e" stroke-width="7"/>',
    '<circle cx="-24" cy="-28" r="19"/><circle cx="24" cy="-28" r="19"/>',
    '<path d="M-41 -8L-39 -46Q-37 -56 -10 -32H10Q37 -56 39 -46L41 -8Z"/><path d="M-34 -21L-32 -39L-17 -29M34 -21L32 -39L17 -29" stroke="none" fill="#ff7988"/>',
    '<circle cx="-30" cy="-31" r="18"/><circle cx="30" cy="-31" r="18"/><circle cx="-30" cy="-31" r="10" stroke="none" fill="#9075cc"/><circle cx="30" cy="-31" r="10" stroke="none" fill="#9075cc"/>'
  ][i];
  const face = [
    '<ellipse rx="15" ry="8" cy="-4" fill="#ff8d48"/><path d="M-9 -4H9" stroke-width="2"/>',
    '<path d="M-6 -4Q-4 3 0 -3Q4 3 6 -4M-2 -8H2L0 -6Z" fill="none"/>',
    '<path d="M-14 -7Q0 6 14 -7" fill="none"/>',
    '<path d="M-5 -7H5L0 -3ZM-10 -2Q-4 4 0 -3Q4 4 10 -2M-44 -9L-32 -6M-42 2L-32 -1M44 -9L32 -6M42 2L32 -1" fill="#332042"/>',
    '<ellipse cy="-3" rx="15" ry="12" stroke="none" fill="#fff3d4"/><ellipse cy="-7" rx="5" ry="3" fill="#332042"/><path d="M0 -7V0L-4 2M0 0L4 2"/>'
  ][i];
  const eyeY = i===2 ? -27 : -13, eyeX = i===2 ? 24 : 20;
  return '<g id="toy'+i+'" stroke="#332042" stroke-width="4.3" stroke-linecap="round" stroke-linejoin="round" fill="'+color+'">'+ears+
    '<rect x="-32" y="-10" width="64" height="58" rx="28"/><ellipse cy="28" rx="20" ry="17" stroke="none" fill="#fff1d2"/>'+
    '<ellipse cx="-23" cy="43" rx="13" ry="10"/><ellipse cx="23" cy="43" rx="13" ry="10"/>'+
    '<ellipse cx="-31" cy="19" rx="12" ry="16" transform="rotate(33 -31 19)"/><ellipse cx="31" cy="19" rx="12" ry="16" transform="rotate(-33 31 19)"/>'+
    '<path d="M-42 -9Q-41 -38 0 -38Q41 -38 42 -9Q45 18 0 18Q-45 18 -42 -9Z"/>'+
    '<g stroke="none"><ellipse cx="-26" cy="-1" rx="8" ry="4.4" fill="#ff698f" opacity=".69"/><ellipse cx="26" cy="-1" rx="8" ry="4.4" fill="#ff698f" opacity=".69"/>'+
    use('eye',-eyeX,eyeY)+use('eye',eyeX,eyeY)+'</g><g stroke-width="3">'+face+'</g>'+
    '<path d="M-14 -27Q-9 -31 -3 -31" stroke="white" opacity=".58" stroke-width="5"/>'+
    '<path d="M-6 28L-4 31M3 31L6 28" stroke-width="2" opacity=".33"/></g>';
}
names.forEach((name,i)=>put('prizes',toy(i)));
for(let i=0;i<42;i++) put('confetti','<rect id="paper'+i+'" width="7" height="14" rx="2" fill="'+candy[i%6]+'"/>');

let state = null, start = 0, last = 0, x = rail(1), from = x, since = 0;
const clamp = t=>Math.max(0, Math.min(1,t));
const ease = t=>{const f=clamp(t);return f*f*(3-2*f)};
const pulse = (cmd) => {
  const button = $([null,'left','right','drop'][cmd]);
  button.classList.add('hit');
  setTimeout(()=>button.classList.remove('hit'),170);
};
function update(s,now){
  if(state && s.position !== state.position){
    pulse(s.position>state.position ? 2 : 1);
    from = x;
    since = now;
  }
  if(s.elapsed !== null && (!state || state.turn!==s.turn || state.elapsed===null)){
    start=now-s.elapsed*1000;
    pulse(3);
  }
  if(!state || s.connected!==state.connected || s.result!==state.result || s.turn!==state.turn || (s.elapsed===null) !== (state.elapsed===null)){
    $('link').textContent=s.connected?'BLE CONNECTED':'FREE PLAY';
    $('score').textContent=s.result===1?'TRY AGAIN':s.elapsed!==null?'GRABBING...':'PRIZES  '+String(s.score).padStart(2,'0');
    $('hint').textContent=s.connected?'BLUETOOTH   /   REMOTE CONTROL':'MOVE   ←   →      /      DROP   SPACE';
    document.querySelectorAll('button').forEach(b=>b.disabled=s.connected || s.elapsed!==null);
  }
  if(!state) from=rail(s.position);
  state=s;
}
function render(now){
  if(!state) return;
  const s=state, t=s.elapsed===null ? -1 : (now-start)/1000;
  const progress=(a,b)=>ease((t-a)/(b-a));
  const goal=rail(s.position), i=s.position/2;
  const win=Number.isInteger(i) && (s.mask & 1<<i);
  const reach=progress(.16,1.04)-progress(1.32,2.1);
  const close=progress(.98,1.27)-progress(2.94,3.15);
  const carry=progress(2.08,2.92)-progress(3.43,4.2);
  const travel=ease((now-since)/230);
  x=from+(goal-from)*travel+(chute-goal)*carry;
  const y=home+reach*(floor-62-home);
  const sway=(goal-from)*.10*Math.sin(travel*2*Math.PI)+Math.sin(carry*2*Math.PI)*7;
  move('crane',x);
  $('cable').setAttribute('height', y-216);
  move('claw',0,y,'rotate('+sway+')');
  $('fingerL').setAttribute('transform','rotate('+(-10*close)+')');
  $('fingerR').setAttribute('transform','scale(-1 1) rotate('+(-10*close)+')');
  move('guide',x);
  $('guide').style.opacity=t>=0 || s.result!==0 ? 0 : .65+.20*Math.sin(now/200);
  for(let k=0;k<5;k++){
    const caught=win && k===i && t>1.25;
    const fall=clamp((t-3.05)/.49);
    $('toy'+k).style.display=(s.mask & 1<<k) && !(caught && fall===1) ? '' : 'none';
    const tilt=caught ? 1.4*sway+fall*26 : [-6,3,-2,7,-4][k]+Math.sin(now/570+k)*1.6;
    move('toy'+k,caught?(fall?chute:x):rail(k*2),caught?y+62+fall*fall*380:floor,'rotate('+tilt+')');
  }
  const past=s.result!==0 ? (now-start)/1000 : t;
  const won=s.result>1 || (t>3.43 && win);
  const party=won && past>3.32 && past<4.64;
  $('reward').setAttribute('visibility', won || s.result===1 ? 'visible':'hidden');
  if(won || s.result===1) {
    const prize=s.result>1 ? s.result-2 : i;
    $('cheer').textContent=won?'Got '+names[prize]+'!':'So close!';
    const pop=won ? ease((past-3.43)/.25) : 1;
    move('reward',360,408,'rotate(-5) scale('+(pop*(1+.04*Math.sin(now/200)))+')');
  }
  $('confetti').style.display=party?'':'none';
  if(party) for(let k=0;k<42;k++){
    const h=(past-3.32)*1.24, vx=30+(k*53)%660, vy=450+(k*67)%610;
    move('paper'+k,100+vx*h,604-vy*h+960*h*h,'rotate('+(k+h*400)+')');
  }
  if(now-last>140){
    [...$('lights').children].forEach((b,k)=>b.style.color=(k+Math.floor(now/180))%6<2?'#ff9290':'#fff7b2');
    last=now;
  }
}
function frame(now){render(now);requestAnimationFrame(frame)}
let serial=0, shown=0;
async function sync(command){
  const id=++serial;
  try {
    const response=await fetch(command?'/'+command:'/state',command?{method:'POST',headers:{'X-Claw':'play'}}:{});
    if(!response.ok) throw Error();
    const snapshot=await response.json();
    if(id>shown){shown=id;update(snapshot,performance.now())}
  } catch {
    if(id>shown){state=null;$('hint').textContent='WAITING FOR CABINET'}
  }
}
function play(command){
  if(!state || state.connected || state.elapsed!==null) return;
  sync(command);
}
['left','right','drop'].forEach((id,k)=>$(id).onclick=()=>play(k+1));
window.onkeydown=e=>{
  const cmd={ArrowLeft:1,ArrowRight:2,Space:3}[e.code];
  if(cmd){ e.preventDefault(); if(!e.repeat || cmd!==3) play(cmd); }
};
async function follow(){await sync();setTimeout(follow,80)}
follow();
requestAnimationFrame(frame);
