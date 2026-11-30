'use strict';
const NS='http://www.w3.org/2000/svg';
function el(tag,attrs={},text=''){const node=document.createElementNS(NS,tag);for(const[k,v]of Object.entries(attrs))node.setAttribute(k,v);node.textContent=text;return node;}
const caro=document.getElementById('caro-art');
const board=el('g',{transform:'translate(125,14) rotate(-8 130 120)'});
board.append(el('rect',{x:-12,y:-12,width:267,height:267,rx:8,fill:'#f9fcfe',stroke:'#b6c9de','stroke-width':2}));
for(let i=0;i<=10;i++){board.append(el('line',{x1:i*24,y1:0,x2:i*24,y2:240,stroke:'#cbd9e7'}),el('line',{x1:0,y1:i*24,x2:240,y2:i*24,stroke:'#cbd9e7'}));}
for(const[r,c]of[[3,3],[4,4],[5,5],[6,6]]){const x=c*24+12,y=r*24+12;board.append(el('path',{d:`M${x-7},${y-7}L${x+7},${y+7}M${x+7},${y-7}L${x-7},${y+7}`,stroke:'#4777b8','stroke-width':4,'stroke-linecap':'round',fill:'none'}));}
for(const[r,c]of[[3,4],[4,5],[5,4],[6,4]])board.append(el('circle',{cx:c*24+12,cy:r*24+12,r:8,stroke:'#bd6a59','stroke-width':4,fill:'none'}));
caro.append(board);
const chess=document.getElementById('xiangqi-art'), g=el('g',{transform:'translate(137,9) rotate(7 110 120)'});
g.append(el('rect',{x:-19,y:-5,width:254,height:254,rx:7,fill:'#eddbb7',stroke:'#b59d72','stroke-width':3}));
for(let r=0;r<10;r++)g.append(el('line',{x1:0,y1:15+r*24,x2:216,y2:15+r*24,stroke:'#b09d75'}));
for(let c=0;c<9;c++){for(const[a,b]of c===0||c===8?[[15,231]]:[[15,111],[135,231]])g.append(el('line',{x1:c*27,y1:a,x2:c*27,y2:b,stroke:'#b09d75'}));}
for(const y of[15,183]){g.append(el('path',{d:`M81 ${y}L135 ${y+48}M135 ${y}L81 ${y+48}`,stroke:'#b09d75',fill:'none'}));}
g.append(el('text',{x:48,y:128,'font-size':12,fill:'#ac9468','letter-spacing':9},'楚河'),el('text',{x:144,y:128,'font-size':12,fill:'#ac9468','letter-spacing':9},'漢界'));
function piece(r,c,label,red){const x=c*27,y=15+r*24;g.append(el('circle',{cx:x,cy:y,r:10.5,fill:'#fff0d1',stroke:red?'#b0785e':'#9c977c'}),el('text',{x,y:y+5,'text-anchor':'middle','font-family':'serif','font-size':15,fill:red?'#a34e39':'#3b5047'},label));}
for(const[r,c,t]of[[0,0,'車'],[0,1,'馬'],[0,2,'象'],[0,3,'士'],[0,4,'將'],[0,5,'士'],[0,6,'象'],[0,7,'馬'],[0,8,'車'],[2,1,'砲'],[2,7,'砲'],[3,0,'卒'],[3,2,'卒'],[3,4,'卒'],[3,6,'卒'],[3,8,'卒']])piece(r,c,t,false);
for(const[r,c,t]of[[9,0,'俥'],[9,1,'傌'],[9,2,'相'],[9,3,'仕'],[9,4,'帥'],[9,5,'仕'],[9,6,'相'],[9,7,'傌'],[9,8,'俥'],[7,1,'炮'],[7,7,'炮'],[6,0,'兵'],[6,2,'兵'],[6,4,'兵'],[6,6,'兵'],[6,8,'兵']])piece(r,c,t,true);
chess.append(g);
const games={caro:{src:'/caro/',title:'Bàn cờ Caro'},'co-tuong':{src:'/co-tuong/',title:'Bàn Cờ tướng'}};
const frames=new Map();
function route(){
  const name=location.hash.slice(1),playing=Object.hasOwn(games,name);
  document.body.dataset.playing=String(playing);
  document.getElementById('lobby').hidden=playing;
  document.getElementById('play-area').hidden=!playing;
  document.getElementById('loading').hidden=true;
  document.querySelectorAll('[data-route]').forEach(a=>{if(a.dataset.route===(playing?name:'sanh'))a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  frames.forEach(frame=>frame.hidden=true);
  if(playing){
    if(!frames.has(name)){
      const frame=document.createElement('iframe');frame.src=games[name].src;frame.title=games[name].title;
      document.getElementById('loading').hidden=false;
      frame.addEventListener('load',()=>document.getElementById('loading').hidden=true,{once:true});
      frames.set(name,frame);document.getElementById('frames').append(frame);
    }
    frames.get(name).hidden=false;
    document.title=games[name].title+' · Bàn Cờ AI';window.scrollTo(0,0);
  }else{document.title='Bàn Cờ AI · Caro & Cờ tướng';if(name && name!=='sanh')history.replaceState(null,'','#sanh');}
}
window.addEventListener('hashchange',route);route();
