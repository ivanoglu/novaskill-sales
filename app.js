const el=id=>document.getElementById(id),put=(id,v)=>el(id).textContent=v,fmt=v=>v.toLocaleString('ru-RU',{maximumFractionDigits:1})
function tabs(id,initial,action){
 const bs=[...el(id).children];function select(i){bs.forEach((b,j)=>b.setAttribute('aria-pressed',i===j));action(i)}
 bs.forEach((b,i)=>b.onclick=()=>select(i));select(initial)
}
const data=[[92,9],[127,14],[176,18]]
tabs('months',2,i=>{
 let [a,b]=data[i];['warm','hot'].forEach((id,j)=>el(id).innerHTML=data[i][j]+' <em>'+(i?'+'+fmt(100*(data[i][j]/data[0][j]-1))+'% к июню':'База')+'</em>')
 el('plot').innerHTML=data.map((pair,j)=>'<div class="group '+(i===j?'selected':'')+'">'+pair.map(v=>'<div class="bar" style="height:'+v*.77+'px"><div>'+v+'</div></div>').join('')+'<small>'+el('months').children[j].textContent+'</small></div>').join('')
 put('ratio','Соотношение тёплых контактов и горячих заявок ≈ '+fmt(a/b)+' : 1.')
})
tabs('leads',0,i=>{
 put('base',i?'Из 100 горячих заявок':'Из 100 тёплых контактов')
 el('bars').innerHTML=(i?[82,61,43]:[64,18,7]).map((v,j)=>'<div class="row">'+['Начали диалог','Оформили заказ или внесли деньги','Полностью оплатили за 14 дней'][j]+'<b>'+v+'</b></div><div class="meter"><div style="width:'+v+'%"></div></div>').join('')
})
let reserve=20
function calc(){
 let n=+el('count').value,d=7*n-48,f=Math.ceil(n*7/5),s=n<7?0:n===7?1:2
 put('num',n);put('load',fmt(48/n)+' ч');put('percent',fmt(4800/(7*n))+'%');put('six',Math.ceil(n*7/6));put('five',f);put('total',Math.ceil(f*(100+reserve)/100))
 put('status',['Дефицит','Баланс','Резерв'][s]);el('status').style.cssText=['color:#ae3422;background:#ffede9','color:#087356;background:#dcf8ed','color:#5034bd;background:#efeaff'][s]
 put('gap','Доступно '+7*n+' ч при потребности 48 ч. '+(d<0?'Не хватает ':'Запас ')+Math.abs(d)+' ч в день.')
}
el('count').oninput=calc;tabs('reserve',1,i=>{reserve=10*(i+1);calc()})
