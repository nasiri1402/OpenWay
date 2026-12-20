const byId=id=>document.getElementById(id);
const district=byId('district'), search=byId('search'), detail=byId('detail'), list=byId('list');
const modes={all:()=>true,parking:f=>f.properties.category==='P1',priority:f=>f.properties.priority};
const category={P1:'Парковка',P2:'Преграда',P3:'Шлагбаум',P4:'Автомобили',P5:'Территория'};
const state={observed:'Наблюдение',reported:'Сообщение',removal_reported:'Сообщали о снятии',removed_verified:'Снятие проверено',unresolved:'Требует проверки',conflicting:'Сведения расходятся'};
const locations={landmark:'Адресный ориентир',address:'До адреса',approximate:'Примерная точка',unknown:'Без координат'};
const esc=value=>String(value||'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const map=L.map('map',{zoomControl:false,attributionControl:false,zoomSnap:.25,minZoom:9,maxZoom:20,zoomAnimation:false});
L.control.attribution({prefix:false}).addTo(map);
const layerOptions={maxNativeZoom:19,maxZoom:20,keepBuffer:2};
const osm=L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
    ...layerOptions,attribution:'<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap</a>'
});
const layerStatus=byId('layerStatus');
const brand=document.createElement('a');
brand.className='ya-brand';
brand.href='https://yandex.ru/maps/';
brand.target='_blank';
brand.rel='noopener noreferrer';
brand.innerHTML='<img width="88" height="48" alt="Яндекс Карты" src="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAALAAAABgCAYAAAC9ifhxAAAABGdBTUEAALGPC/xhBQAAEvJJREFUeAHtXAl0FEUa7twJCVcIIjcIhkPAx7EoIKfIsQsouqjwuMO9KCxPEdmnoCAPEB4rIIgPAQ2XHIooh3ItIPe9CMqxkIAGiCFAyJ1MZr9/kq7p6umZzCQk04S/3vunu6r+Ovrrv//666+qURQOjAAjwAgwAowAI8AIMAKMACPACDACjAAjwAgwAowAI8AIMAKMACPACDACjAAjwAgwAowAI8AIMAKMACPACDACjAAjwAgwAowAI8AIMAKMACPACDACjAAjwAgwAowAI8AIMAKMACPACDACjECJRcDnYXwyq9VaCv2uBKoIigD5gfThTySc9fHxSdFncLzkIPDQCDCEtgZg7wnqDGoBMhJaJEshB7GloJkQ5HQphyMlAgHTCzAE9zEgPQHUD+RfQNR3QYAHFLAsFzMxAqYWYAhvd2C3AEQmQ2HDKAjx5sJWwuXNhYCvubpj7w2EdyxiX4AehPBSxR3ph0PJQqCgQ3KRogDhHYQGJjtt5Pp1X2XnzkAlNtZPSUjwVXJyHEeSefOSlKAgbRX1tRG+ZwSKBAEIb3NQLCjOgTZvTrC2bJlhVRRrvpScrC+/o0g6zJV6FQFTaWAILPWHbN4ACZV0OBBGjCirREc/KHNCqp4jDy8CphJgwPgyqJYEZw48YT16lFd27QqW0h9/3KI0aZKlREZmK/54jO3bg5TffpMFXyrAkZKIgGkEGNqXJpTjHECeNClMEt7Q0Bxl0aJ7yoAB6YqPxvS9edOXBdgBvRKfYBoBBtJNQLUlxK9d81U++SRMpPn5WZUtWxKV9u2zRJr7N2H4SDpo2LNxHwPX2u+UhjzS8HVBtLKnBloIuQaKBR/MbhtfaVzqgez9ogzXIRHZl1BHmp4N7dKo0RzUFERth4LugqhfR1HmIq5SQBnio75qR6VMxK+C/wYxg4cWegjPqiDNl67cQvwi+Cy4igB+muQSf3UQlSGFkgS6DDoBfsLBdMHfRD1q79CXOXNClcxMO/jDhqUWUHip6pqg1fo28OLOIO0gqD+IhNMo/A6+j5HRBvSqEYMbaUmoYzH45kMYcGsNx/1I0BCQ048BfBeQvwhl1uOe5gCzQb1BdlwQUQN4juJ+G2gYiATRKKSBbz4yloF6gagPDUFOA/gJJ+LfiL7Qh22KYAiCN3oGgDai3VZS25GREcqlS3a79tdf45X69SXNIfj79i2rrF1LLzg3JCffUEJJmZkufIUebQJ9DtJq+/w6uhcMJPSN82P0IJ+wdGdJXlvleURGQoj/p0301j0NE2YJtaWOxMX5SsJbubLFqfBKBU0fGYgebgB5Irz0UDRCPUjhpTo9FV4qQ5p6MxROZYp4O5hJgCtIYFy5IoPboEGWlP9wR8yEe0GQLI9CzheaClJjAcuYwgbG11wG/bebCvQw8fHySw4Pt02iCvicyh9//OE7f/58YWJ06NAhs3v37jTxkcL7778flpGRYUt78sknLcOGDXOYeMXExPguXrxY1CVVoIuEhIRYp06d6nJL53WsLM6bNy/09OnTAfF47kqVKlm6du2aMXLkyLSyZcsaPvcVfOBLliwJUZsj/k6dOjl85B999FFoUlKSzVQsX768ddKkSYZ9uYYJ87Jly0KOHj0aGBcXZ1MelTHqtW/fPnP06NGpBv3ogvcGSyJ3cqv245G8AogIkLxy9vXXt/Hm7Ctur7+e4sCjLUP5Wn7dShxeTDzAJWGw0YQJE+4b1RcaGkp2oY2nY8eO6UY8e/fupb3Goi5X9+XKlbMY1aGmffnll4mBgYE0KXKor2rVqlknTpyIV3m11507dyZoy0yZMuWeNp/uN2/efDs/nuzs7LjJkycn+fr6GvaBypcpU8Zy8uRJo37ISgfMxR1kLVfcrdvbI7eRHKpVk2e69+6Zpa9yPwsR++abb4IGDx5cLlPradHUh1HDv0ePHuHQygWabL/33nul1eoqVqxoefvttx2072uvvVZuxowZpXOM9pPkFYYG98WHTR+YNqRB+zpofC1DcdybwoQAENnQGPfxwAJwpXp12dsQEyPbxMWBjpM2LBa5a2PHjk2GlhIvODo6OgRmgUtsaVhHubJ4bptwQlPnTJs2LYnMFjJPvvvuO5t5cOPGDT+khy1YsIDwcTusXbs2+MyZM0JDwnRIhhBK5adPnx66ceNGYYb4+/tbhw4dmvrCCy9kpKen++zevTsQ9ZTKyspS6tSpIz+0olyRKnvUI3iRe2nYE4ShzRoSkgOpyDUj4Hu0JiTcEPlaXrovRhPip59+koZv2I83tf1q27Ytnf6wmQTOTIhZs2bRqGPjoevq1asT1TrS0tLiatasSdrNlg872pKammrHBs/ryoTABxZXr149su9t5atXr54Fu14qf+vWrRtacwlKJOfbb7+9rfZBvV68ePFWVFRUshrXXJegfq8HMw3LRyQ0/KBwe/WyT6BIUy1Z4tbESaqnCCKwG6VaAwKEopPSXUWWL18unuXpp5/O7Nu3rzjyFBwcrLz55ptiuIdA++KjkfaGuqp7xYoVIRcuXBCdgn2cDDtbKkKTxpSUFPH+hw8fnvrSSy/lzl41nDQiLF26lFbk9OGSPsEbcfEA3mhc1yathslh+HC7AFPOzJlh8A173ZTQCzANvXLHXcfIg/CbZuNR586dHbwhrVu3luzLffv2yRLopAnq24cffihW9urXr581ZMgQGUeUhbbVLkNbJ06cKD4YJ1Xrk/frE7wRN5MA7wMAQgvZwHj++UylUyd72v37vspzz1VQNm1yWxsVBaj6SZdeu+XXJrwYQjsSL7mq9GWaNm2qmhC2LAzlbn24n332WanY2Fhhf0OY78PDIFVPH5BWQzdu3DjbwMaVyugiB2FyyCOmjqG4ouJBi6tBZ+0AELIB1yJ/sMSzfv1dpUWLCOXq1dy+xsf7Kb17hysREbQyl63Urm1RyNw4dswtDSXVXcDIPZ1HpFSpUh5pYLikJAGuUaOGfoKEwyRBCvmQYT7YJnnwPef7rjDxUuBRENq3efPmmX369HEwC06dOiXV1apVK4cPCNAcADUFCVMnD65TuNIeDlME6UFM0KNF6ANtqrH3ixYwdu5MVPr3L6scOmTXvAkJfsrPPxMVe7fv3Lkj3FoQ3hyYEB71ARpS0qbVqlVzEGCqkFxXEGBb3fhoRJvOGqOFGvJaqPkQZkPPxS+//CJ1uG7durJRn1vBPFxiQH1AkaBU0F7QVprw4WqKID2It3sEYGjX13T0Y6rUlyeesEBQE5UhQ8oqX32l1wgSq7uRS7Cl169fb/8g8gpiBp+voECAxZgML4NH2peagddCCBnF+/fvX46u+pCcnCzaUTWxnkeNE+/ChQuFSwwrjRldunQx0qxY5JRXOfEBGQlkLN5HHOr/RG3DjFdTCTABBNA+hxC3xO1fJcDIjtNpDmXMmBSlatVc7bVuXbBy5ozbZsT3338fQiS14Wbk7t27QsixxGr08l3WpBVMYty+fbt2QmVYlvyyhhl5iVjRC7l9+7b4MD744AND7Uvs+vbDwsKMPkKn5V31o7jzTCfAeQCcxVUW4N27A5STJ+0CWqdOtrJwYRIkPrfI2bP+nghwYYBOoJPQeQH7CzwWYPh0XQqjWrcnV72GPnz4cEC7du0kT4Zan759TEKNBNjBdlbLm+lqOgGG9qVhPcoBpNmzxeTElkd+UlV4HZjzT8A+g+wnyDTRhQMHDgS6WlYldsziBW61atVyqENXpUMUXgyRhsmaFStvjkvpgiP3Jj9fM5akU6GFS6naFQslYaNGjUrTrhCqVeonnU60O+FteiEWL0J9OBNcadIg75Ul7frjj3Z7lbReVBRNKgocsAcgfe7cuQ7DJIbTSnDwu9SQsJ8FbnD0G02AXPaLBAjDvY2HlqXhp7W7Cl2WdJ4ZERGRM27cuBTsPrMtxycmJvphEhc6c+bMZH0pvcng5Hlp3Tm3k/oKTBQXQ6EZ+gTtS4Iz0qEvs2cTmHahiopK8dZpC9pYAxtY4BYZGemxBi5durQYsrHw4AMBcnjkgiS88847KRUqVBD9wf6J0Jt02FUXwsPDJbOHtprqWChaF+8jENQV9A9Qf1ANAz6vJhl13Jsd6orG60gdIHDXrbNPtgICrMr48YXSvlL9HkbOnz8vtC8VxUqXxxqY9tlqm9WaJNp0T+/pw4AQC40LW9eX9jfr62nYsKHU56uqj11mHIwo+YKXg/4Fmg06BCGeDpIwQLrXgtkEeLQDEnPnygc7X3klDZ4HSYM4lCnChGPHjolFCLJfGzRoIAmDO03TypeW7/jx4w9MILCHIpXse7V+2nNBLkM1Tle0L03usOdYPJOGrzPuq2ridEuj4FDQFIqYIZhGgPFVtwAgf5FAuX/fR/niC9nv+9ZbD2a8lRpyP/LDDz8Il1ebNm0ysFrmfuE8zmeffdY+i0Patm3bRJ0eV6YrQCt4OAEitDCZKNiwbt+mCv6nnnrK8jj9MUxeIAH2cM/xELOYE6YRYGDpqH0//bSUgs3UKtBKu3YZSvPmQruI9GK6wcTIh7wUanPdunUr0Cy9Z8+eGbSCp9aDvb/BdKRHjRf2ij29adhOKbTshg0bgrVaHr52bPTrJSaOtHjzKWHtfqC+vuw+e9FxPjDQCtNFfM1k93aT6qAtiwsXyjuwx4/3qvaFoAVpV+pIEKU+uxmB8CrwgogdYrQ5CNspy8EFZp+o5tVFk7ARI0aUgZYWH05+zdDmHWyC13pYfGAbS1r4jTfeSAGfmEzOmTMnDJrYwZShj5bO1Rm0Kb8vA4biSHLocHE0atAGeR7klxcdHYyTmHbbjdxVBvtVDep64ElYuPChUxF79uwRrjxy/js72KmdlNECA9xbpXFQMwdDufgA4eJKxlJ2iOq3PXjwYBCG9oiBAwemYQO6hQT30KFDgdQmNqPbsDE6hOrsYWkTD23mgVDaBB+nK4J37NgRiNMWNvOlUaNGlkGDBqXCRrYJJ034cAawwhisbj7zzDNZtNhB9v7KlSttK3z9+vVLq127thg10G4TKJ5K0Oa3nPXhkUgHCOVBV0HSiQFro0aZUA/2Q53z59914NGWKcITGZgE0UsibVVggrstU99/OgHh5+dHQpFvvXRCQ1ve1YkMlU9/cqRZs2YZah5dIaRxLVq0oFEk3/ahoY3w74iyXg1mMCE6AQGh2WxobNkSiH0P9pkx+S0LuXDhVZSdNE4nICDEidoJlRErjsynw3y5Y5TnKo20LY7aCzMH2zjpjJuYMNIEFEKeCG3t0i1J7Rud1kDb8qjpqjNFlGcGE6KKw7PRStjEiXYbrlmzLAV2o8vw4osZinZfre6YT5UqVXJw6kDUid1akidArRvH7VO0/wuhpmuvAwYMSNX7crX56v3+/fsDYQbIH6eamXeFHZ2Jzep/rlmzJnjr1q1BOAzqRzYxrazRpvbevXun44ydmJCpxTGcW7TPY8RDvDg6lLRq1SohtPfJs6MJ9F8R69atu3fkyJFUHEYNPnfunO2/KWi1jnzcEO40nIw2woq8GOc0VXnlVnoYb/QAQ9nf0S790Zxpw+XLl/2wZPyY2kEIZQJcYQ5Cpear13fffTcMS7m2yRNMiCycgkhQ80rA9WvYv//09nOYwYTYDRBcDmEGIJ1HWpxBOicVDwKH0czk4mnKdSteF2B8xfTfuVNdd1PKJffTBNAkkHDGSxwcKSoEaML5b9CreG/CDVhUjblTr9cFmDoJMFbiMhZ0g+Iuwmnk9Qb/f0E7cT8AdMkFP4F8EORK0M8gfzFI2Me4L65Abf8HpHVPGbUdi0Q64vM30AYjBk3aUdz3BkWDyLvgLNCkcBpoEeimM6a8dMJxDagtcJ8N8tpikr6fXreBtR2CPUx+30gQ2ZvavhFg1wDcNVylgDL0EdYEVQdpP0j6LwP6J3L6U45w3NcFaWeCVGcM8n/Hlf7RnCY6xBMBmgWi+myBDktikiO8InBHZWt3lIGJhOFj0AxbgbyfGPwJoHr+jc63wWWlf/GL0f40tF0BRVqDKucRPQd9zHEg+tf1s7iKAH7aoFMfRFc10ETrAnjFFkjw0fMSH/15ojZQ3VfAa7PjwUfttQTVAlEfCH9ajqa6qO3j4BXeDMRNE7RCYppOebsjeKEL0YeXPejHHvAOBdFo4O9BuTEQjE0e8DOrDgGtxtJlPdLR1R4+/ao8DbXeg3KkBXd5wM+sBgiwABuAAmE8iGSyOd0Jy8G/NY9xKq6/ulGIlpTHoZw37G43uvfwsLAJ4eJdwZTogOwRoCYgsqPVcA83ZBuu0AivLQ9lAnFDE9IuILI/KU6BJlTXQMdBNBG6jisHRoARYAQYAUaAEWAEGAFGgBFgBBgBRoARYAQYAUaAEWAEGAFGgBFgBBgBRoARYAQYAUaAEWAEGAFGgBFgBBgBRoARYAQYAUaAEWAEGAFGgBFgBBgBRoARYAQYAUaAEWAEGAFGgBFgBBgBRoARYAQYAUagRCLwf4rQK3AgrivFAAAAAElFTkSuQmCC">';
L.DomEvent.disableClickPropagation(brand);
let tiles,loadTimer,noticeTimer;
function setBase(next,name){
    clearTimeout(loadTimer);
    clearTimeout(noticeTimer);
    layerStatus.textContent='';
    if(tiles)tiles.remove();
    tiles=next;
    const ya=name==='Яндекс Карты';
    map.getContainer().classList.toggle('ya',ya);
    if(ya)map.getContainer().append(brand);
    else brand.remove();
    if(navigator.onLine)tiles.addTo(map);
}
function connectLayer(layer,name){
    let failures=0,loaded=false;
    function fallback(){
        if(tiles!==layer)return;
        setBase(osm,'OpenStreetMap');
        layerStatus.textContent='Не удалось загрузить '+name+'. Проверьте ключ и доступ к тайлам. Включена OpenStreetMap.';
        noticeTimer=setTimeout(()=>layerStatus.textContent='',8500);
    }
    layer.on('tileload',()=>{loaded=true;failures=0});
    layer.on('tileerror',()=>{if(++failures>=3)fallback()});
    setBase(layer,name);
    loadTimer=setTimeout(()=>{if(!loaded&&navigator.onLine)fallback()},12000);
}
function useDGIS(key){
    const url='https://tile{s}.maps.2gis.com/v2/tiles/online_hd/{z}/{x}/{y}.png?key='+encodeURIComponent(key);
    connectLayer(L.tileLayer(url,{...layerOptions,subdomains:'01234',attribution:'<a href="https://2gis.uz/tashkent" target="_blank" rel="noopener">© 2ГИС</a>'}),'2ГИС');
}
const configuredKey=document.querySelector('meta[name="dgis-tiles-key"]').content.trim();
const yandexKey=document.querySelector('meta[name="yandex-tiles-key"]').content.trim();
function useYandex(key){
    const url='https://tiles.api-maps.yandex.ru/v1/tiles/?lang=ru_RU&l=map&projection=web_mercator&x={x}&y={y}&z={z}&apikey='+encodeURIComponent(key);
    connectLayer(L.tileLayer(url,{...layerOptions,maxNativeZoom:20,updateWhenIdle:true,attribution:'<a href="https://yandex.ru/legal/maps_termsofuse/" target="_blank" rel="noopener noreferrer">Условия использования Яндекс Карт</a>'}),'Яндекс Карты');
}
if(yandexKey)useYandex(yandexKey);
else if(configuredKey)useDGIS(configuredKey);
else setBase(osm,'OpenStreetMap');
const trial=byId('yaTrial');
function openTrial(){
    if(location.hash!=='#yandex'||trial.open)return;
    trial.querySelector('iframe').src='https://yandex.uz/map-widget/v1/?ll=69.279737%2C41.311151&z=11&lang=ru_RU';
    trial.showModal();
}
trial.querySelector('button').onclick=()=>trial.close();
trial.onclose=()=>{
    trial.querySelector('form').reset();
    trial.querySelector('iframe').removeAttribute('src');
    if(location.hash==='#yandex')history.replaceState(null,'',location.pathname+location.search);
};
trial.querySelector('form').onsubmit=e=>{
    e.preventDefault();
    const key=byId('yaKey').value.trim();
    if(!key)return;
    trial.close();
    useYandex(key);
};
window.addEventListener('hashchange',openTrial);
openTrial();
window.addEventListener('online',()=>tiles.addTo(map).redraw());
L.control.zoom({position:'topright',zoomInTitle:'Приблизить',zoomOutTitle:'Отдалить'}).addTo(map);
const kind=byId('kind');
const wide=()=>matchMedia('(min-width:981px)').matches;
const icons=[
 ['Все','#73aaff','M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z'],
 ['Дуги','#a385ed','M3 20v-9a9 9 0 0 1 18 0v9M1 20h4m14 0h4M12 3v17M9 20h6'],
 ['Рамки','#f59d52','M3 20V6a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v14M1 20h22M4 19l8-11 8 11'],
 ['Навесы','#55b995','M2 9l10-6 10 6H2M4 9v12M20 9v12M8 20v-4l2-3h4l2 3v4M8 17h8'],
 ['Другие','#739beb','M3 7h18v6H3zM6 13v7m12-7v7M6 13l4-6m4 6 4-6'],
 ['Шлагбаумы','#c31b36','M3 21V7h4v14H3ZM7 7h15v5H7M9 12l3-5m3 5 3-5M1 21h8']
];
Array.from(kind.options).forEach((opt,i)=>{
 const btn=document.createElement('button'),[label,bg,path]=icons[i];
 if(opt.value==='gate')btn.className='gateFilter';
 btn.title=opt.text;btn.setAttribute('aria-label',opt.text);
 btn.style.setProperty('--bubble',bg);
 btn.innerHTML='<span class="bubble"><svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="'+path+'"/></svg></span><span>'+label+'</span>';
 btn.onclick=()=>{kind.value=opt.value;kind.onchange()};
 byId('types').append(btn);
});
const palette={
    '01':['#166ccf','#eef6ff'], '02':['#b63073','#fff0f7'],
    '03':['#50761d','#f2f8e6'], '04':['#cc3651','#ffedf1'],
    '05':['#00869b','#e3fafd'], '06':['#aa7000','#fff6db'],
    '07':['#4754b9','#edefFF'], '08':['#7239ea','#f1eaff'],
    '09':['#bb4c13','#fff2e6'], '10':['#9b389f','#faedfc'],
    '11':['#138449','#e8f8ef'], '12':['#00866a','#e8fff3']
};
function color(p){return p.kind==='gate'?'#c31b36':palette[p.district][0]}
function numberTag(p){return '<b class="num'+(p.kind==='gate'?' gateNumber':'')+'" style="--color:'+color(p)+';--pale:'+(p.kind==='gate'?'#ffedf0':palette[p.district][1])+'">'+p.number+'</b>'}
function device(p){
    if(p.kind==='gate')return 'gate';
    const type=p.device_type.toLowerCase();
    return /дуг/.test(type)?'arch':/рам/.test(type)?'frame':/бокс|навес|крыт/.test(type)?'cover':'other';
}
const country=L.featureGroup().addTo(map);
const outlines=new Map();
const labels=L.layerGroup();
const all=collection.features;
const counts=Object.fromEntries(Object.keys(districts).map(code=>[code,all.filter(f=>f.properties.district===code).length]));
const sortedDistricts=Object.keys(districts).sort((a,b)=>{
    if(counts[a]&&counts[b])return a.localeCompare(b);
    return counts[b]-counts[a]||districts[a].name.localeCompare(districts[b].name,'ru');
});
district.add(new Option('Все районы · '+all.length,''));
for(const code of sortedDistricts){
    const area=districts[code];
    const count=counts[code];
    district.add(new Option(area.name+' · '+count,code));
    const polygon=L.geoJSON(area.geometry,{interactive:false}).addTo(country);
    outlines.set(code,polygon);
    const icon=L.divIcon({className:'region',iconSize:[0,0],html:'<span style="--district-color:'+palette[code][0]+'">'+esc(area.name)+'</span>'});
    L.marker(area.label,{icon,interactive:false,keyboard:false,pane:'overlayPane'}).addTo(labels);
}
for(const opt of district.options){
    const item=document.createElement('button');
    const [name,num]=opt.text.split(' · ');
    item.innerHTML=(opt.value?'<i style="--color:'+(palette[opt.value]?.[0]||'#a1a5b7')+'"></i>':'<svg aria-hidden="true" focusable="false"   class="lucide lucide-layers"   xmlns="http://www.w3.org/2000/svg"   width="24"   height="24"   viewBox="0 0 24 24"   fill="none"   stroke="currentColor"   stroke-width="2"   stroke-linecap="round"   stroke-linejoin="round" >   <path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z" />   <path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12" />   <path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17" /> </svg>')+'<span>'+esc(name)+'</span><b>'+num+'</b>';
    item.dataset.area=opt.value;
    if(num==='0')item.dataset.empty='';
    item.onclick=()=>{district.value=opt.value;district.onchange()};
    byId('areas').append(item);
}
function phoneLayout(){return map.getSize().x<660}
function arrangeLabels(){
    const occupied=[...document.querySelectorAll('.group,.place,.legend,.tools>*,.mapbutton,.leaflet-control-zoom')].map(el=>el.getBoundingClientRect());
    const rect=byId('map').getBoundingClientRect();
    [...document.querySelectorAll('.region span')]
    .sort((a,b)=>b.offsetWidth-a.offsetWidth).forEach(el=>{
        el.style.visibility='hidden';
        for(const [dx,dy] of [[0,0],[0,-22],[0,23],[-26,0],[28,0],[0,-40],[0,41],[-29,-20],[35,21],[18,18],[6,44],[42,8],[48,-8],[-45,12],[-4,50]]){
            el.style.transform='translate(-50%,-50%) translate('+dx+'px,'+dy+'px)';
            const b=el.getBoundingClientRect();
            if(b.left<rect.left||b.right>rect.right||b.top<rect.top||b.bottom>rect.bottom)continue;
            if(occupied.some(o=>o.left<b.right+3&&o.right>b.left-3&&o.top<b.bottom+3&&o.bottom>b.top-3))continue;
            el.style.visibility='visible';
            occupied.push(b);
            break;
        }
    });
}
function showLabels(){
    if(map.getZoom()<13&&!district.value&&!phoneLayout())labels.addTo(map);
    else labels.remove();
    requestAnimationFrame(arrangeLabels);
}
map.on('moveend resize',showLabels);
function fitArea(){
    if(!wide()&&document.body.classList.contains('table'))return;
    const overviewMode=!kind.value && !(document.body.classList.contains('table') && search.value.trim());
    const area=overviewMode||!view.length
        ? (district.value ? outlines.get(district.value) : country)
        : L.geoJSON(view);
    const top=wide()?22:document.querySelector('.tools').getBoundingClientRect().bottom-byId('map').getBoundingClientRect().top;
    map.fitBounds(area.getBounds(),{paddingTopLeft:[35,top+45],paddingBottomRight:[75,104],animate:false,maxZoom:16});
    showLabels();
}
const pins=L.layerGroup().addTo(map);
function spread(){
    const used=[],size=map.getSize(),box=byId('map').getBoundingClientRect();
    const obstacles=[...document.querySelectorAll('.tools>*,.legend,.leaflet-control')].filter(el=>
        el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden'
    ).map(el=>el.getBoundingClientRect());
    // Keep isolated markers anchored, including those between the floating controls.
    const points=[...markers.values()].map(m=>({m,pt:map.latLngToContainerPoint(m.getLatLng())}));
    points.sort((a,b)=>Number(b.m.getElement()?.classList.contains('chosen'))-Number(a.m.getElement()?.classList.contains('chosen')));
    for(const {m,pt} of points){
        const node=m.getElement();
        if(!node)continue;
        let dx=0,dy=0;
        if(pt.x>=0&&pt.x<size.x&&pt.y>=0&&pt.y<size.y){
            outer:for(let radius=0;radius<=156;radius+=4){
                for(let n=0;n<(radius?36:1);n++){
                    const x=Math.round(radius*Math.cos(n*Math.PI/18)),y=Math.round(radius*Math.sin(n*Math.PI/18));
                    const a=pt.x+x,b=pt.y+y;
                    if(a<17||b<17||a>size.x-17||b>size.y-17)continue;
                    if(obstacles.some(r=>a+box.left>r.left-17&&a+box.left<r.right+17&&b+box.top>r.top-17&&b+box.top<r.bottom+17))continue;
                    if(used.some(([u,v])=>Math.hypot(a-u,b-v)<32))continue;
                    used.push([a,b]);dx=x;dy=y;break outer;
                }
            }
        }
        node.style.marginLeft=(dx-14)+'px';node.style.marginTop=(dy-14)+'px';
    }
    requestAnimationFrame(arrangeLabels);
}
map.on('moveend resize',spread);
let mode='all',unplaced=false,view=[],selected=null;
const markers=new Map();
const phone=()=>matchMedia('(max-width:760px)').matches;
function badge(p){
 return '<div class="tag">'+numberTag(p)+esc(p.device_type)+'<em>'+p.id+'</em></div>';
}
function link(url,title){
    return /^https?:\/\//.test(url)?'<a rel="noopener noreferrer" target="_blank" href="'+esc(url)+'">'+title+'</a>':'';
}
let overview=null;
function centerSelected(marker){
    map.stop();
    const box=byId('map').getBoundingClientRect(),card=detail.getBoundingClientRect();
    const target=wide()?map.getSize().divideBy(2):phone()
        ?L.point(box.width/2,(card.top-box.top+104)/2)
        :L.point((card.left-box.left)/2,box.height/2);
    const zoom=Math.max(17,map.getZoom());
    const center=map.unproject(map.project(marker.getLatLng(),zoom).add(map.getSize().divideBy(2)).subtract(target),zoom);
    if(matchMedia('(prefers-reduced-motion: reduce)').matches)map.setView(center,zoom,{animate:false});
    else map.flyTo(center,zoom,{duration:.65});
}
function closeDetail(restore=true){
    if(selected){
        markers.get(selected)?.getElement()?.classList.remove('chosen');
        byId(selected)?.classList.remove('selected');
    }
    selected=null;
    detail.hidden=true;
    document.querySelector('nav .brand').inert=false;
    if(restore&&overview){
        map.stop().setView(overview.center,overview.zoom,{animate:false});
        overview=null;
    }
    list.inert=false;
    byId('list').previousElementSibling.inert=false;
}
function selectFeature(f,fromList){
    closeDetail(false);
    const p=f.properties;

    selected=f.id;
    const row=byId(f.id);
    row.classList.add('selected');

    const marker=markers.get(f.id);
    let mapLink='';
    if(marker){
        const [x,y]=f.geometry.coordinates;
        marker.getElement()?.classList.add('chosen');
        mapLink=link('https://yandex.uz/maps/?ll='+x+','+y+'&z=18&pt='+x+','+y+',pm2rdm','Яндекс Карты');
    }
    const precision=p.location_note||({unknown:'В материалах нет надёжной привязки к точке.',address:'Координаты относятся к адресу. Положение объекта требует уточнения.',approximate:'Метка показывает примерное расположение объекта.'})[p.precision];
    detail.innerHTML='<div class="line"><b>'+esc(p.district_name)+' район</b><button class="close" aria-label="Закрыть"><img alt="" width="18" src="data:image/svg+xml;base64,PCEtLSBAbGljZW5zZSBsdWNpZGUtc3RhdGljIHYwLjQ2OC4wIC0gSVNDIC0tPgo8c3ZnCiAgY2xhc3M9Imx1Y2lkZSBsdWNpZGUteCIKICB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciCiAgd2lkdGg9IjI0IgogIGhlaWdodD0iMjQiCiAgdmlld0JveD0iMCAwIDI0IDI0IgogIGZpbGw9Im5vbmUiCiAgc3Ryb2tlPSIjN2U4Mjk5IgogIHN0cm9rZS13aWR0aD0iMiIKICBzdHJva2UtbGluZWNhcD0icm91bmQiCiAgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIKPgogIDxwYXRoIGQ9Ik0xOCA2IDYgMTgiIC8+CiAgPHBhdGggZD0ibTYgNiAxMiAxMiIgLz4KPC9zdmc+Cg=="></button></div>'+
        badge(p)+'<h2>'+esc(p.address)+'</h2><div class="sub">'+(p.precision==='landmark'?'Ориентир · место не подтверждено':state[p.status])+(p.source_date?' · '+esc(p.source_date):'')+'</div>'+
        '<p>'+esc(p.observation)+'</p>'+
        (p.alternative?'<p class="sub">'+esc(p.alternative)+'</p>':'')+
        '<div class="notes">'+esc(precision)+(marker?'<br>'+f.geometry.coordinates.slice().reverse().join(', '):'')+'</div>'+
        '<div class="actions">'+link(p.source_url,p.source_url===p.pano_url?'Панорама':'Источник')+
        (p.source_url!==p.pano_url?link(p.pano_url,'Панорама'):'')+mapLink+link(p.location_source,'Ориентир OSM')+'</div>';
    showEvidence(p);
    detail.hidden=false;
    document.querySelector('nav .brand').inert=true;
    list.inert=true;
    detail.focus({preventScroll:true});
    detail.scrollTop=0;
    if(marker&&(wide()||!document.body.classList.contains('table'))){
        overview??={center:map.getCenter(),zoom:map.getZoom()};
        centerSelected(marker);
    }
    detail.querySelector('.close').onclick=()=>{
        closeDetail();
        (fromList?row:marker.getElement())?.focus({preventScroll:true});
    };
}
function render(){
    closeDetail();
    [...byId('types').children].forEach((btn,i)=>btn.setAttribute('aria-pressed',i===kind.selectedIndex));
    pins.clearLayers();
    markers.clear();
    for(const [code,outline] of outlines){
        const chosen=code===district.value;
        const tint=palette[code][0];
        outline.setStyle({
            color:tint, fillColor:tint,
            opacity:chosen ? 1 : district.value ? .4 : .83,
            weight:chosen ? 3 : 1.5,
            fillOpacity:chosen ? .22 : district.value ? .065 : .155
        });
    }
    outlines.get(district.value)?.bringToFront();
    for(const button of byId('areas').children) button.setAttribute('aria-pressed',button.dataset.area===district.value);
    const query=(document.body.classList.contains('table')?search.value:'').trim().toLowerCase().replaceAll('ё','е');
    const exact=query.match(/^№?\s*([0-9]+)$/);
    const candidates=all.filter(f=>{
        const p=f.properties;

        if(kind.value&&device(p)!==kind.value)return false;
        if(exact)return p.number===Number(exact[1]);
        const data=[p.id,p.address,p.district_name,p.observation,p.device_type].join(' ').toLowerCase().replaceAll('ё','е');
        return query.split(/[ ,]+/).every(word=>data.includes(word));
    });
    // Calculate each district before restricting the results to the selected district.
    const totals=new Map();
    for(const f of candidates.filter(modes[mode])){
        const code=f.properties.district;
        totals.set(code,(totals.get(code)||0)+1);
        totals.set('',(totals.get('')||0)+1);
    }
    for(const option of district.options){
        const code=option.value, count=totals.get(code)||0;
        const button=byId('areas').children[option.index];
        const label=(code?districts[code].name:'Все районы')+' · '+count;
        if(option.text!==label)option.text=label;
        button.querySelector('b').textContent=count;
        button.toggleAttribute('data-empty',count===0);
    }
    const matching=candidates.filter(f=>!district.value||f.properties.district===district.value);
    for(const button of document.querySelectorAll('[data-mode]')){
        button.setAttribute('aria-pressed',button.dataset.mode===mode);
        button.querySelector('b').textContent=matching.filter(modes[button.dataset.mode]).length;
    }
    const filtered=matching.filter(modes[mode]);
    const missing=filtered.filter(f=>!f.geometry).length;
    if(!missing)unplaced=false;
    byId('missing').hidden=!missing;
    byId('missing').setAttribute('aria-pressed',unplaced);
    byId('missing').textContent=unplaced?'Вернуться ко всем':'Без координат · '+missing;
    view=filtered.filter(f=>!unplaced||!f.geometry).sort((a,b)=>a.properties.number-b.properties.number);
    const n=view.filter(f=>f.geometry).length;
    byId('total').textContent=unplaced?'Без координат · '+missing:String(n);
    list.replaceChildren();
    list.scrollTop=0;
    byId('noResults').hidden=!!view.length;
    if(!view.length){
        const message=district.value&&!counts[district.value]
            ?'В этом районе пока нет отметок на карте.'
            :query?'Нет совпадений. Измените запрос или фильтры.':'Нет отметок для выбранного типа ограждений.';
        byId('noResults').textContent=message;
        const empty=document.createElement('p');
        empty.className='empty';
        empty.textContent=message;
        list.append(empty);
    }
    for(const f of view){
        const p=f.properties;
        const row=document.createElement('button');
        row.id=f.id;
        row.className='entry';
        row.innerHTML=numberTag(p)+'<span><strong>'+esc(p.address)+'</strong><span class="sub">'+esc(p.district_name)+' район'+(p.kind==='gate'?' · '+esc(p.device_type):'')+'</span></span><span class="extra">'+esc(p.device_type)+'</span><span class="extra">'+p.id+'</span><img alt="" width="18" src="data:image/svg+xml;base64,PCEtLSBAbGljZW5zZSBsdWNpZGUtc3RhdGljIHYwLjQ2OC4wIC0gSVNDIC0tPgo8c3ZnCiAgY2xhc3M9Imx1Y2lkZSBsdWNpZGUtY2hldnJvbi1yaWdodCIKICB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciCiAgd2lkdGg9IjI0IgogIGhlaWdodD0iMjQiCiAgdmlld0JveD0iMCAwIDI0IDI0IgogIGZpbGw9Im5vbmUiCiAgc3Ryb2tlPSIjN2U4Mjk5IgogIHN0cm9rZS13aWR0aD0iMiIKICBzdHJva2UtbGluZWNhcD0icm91bmQiCiAgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIKPgogIDxwYXRoIGQ9Im05IDE4IDYtNi02LTYiIC8+Cjwvc3ZnPgo=">';
        if(document.body.classList.contains('table')&&photos[p.id]){
            const thumb=document.createElement('span'),img=new Image();
            thumb.className='thumb';img.alt='';img.loading='lazy';img.src=photos[p.id].thumb||photos[p.id].src;
            thumb.append(img);row.append(thumb);
        }else if(document.body.classList.contains('table')&&p.kind==='gate'){
            const thumb=document.createElement('span');
            thumb.className='thumb gateSymbol';
            thumb.append(byId('types').querySelector('.gateFilter svg').cloneNode(true));
            row.append(thumb);
        }
        row.onmouseenter=()=>markers.get(f.id)?.getElement()?.classList.add('hover');
        row.onmouseleave=()=>markers.get(f.id)?.getElement()?.classList.remove('hover');
        row.onclick=()=>selectFeature(f,true);
        list.append(row);
        if(!f.geometry)continue;
        const icon=L.divIcon({className:'place'+(p.kind==='gate'?' gatepin':'')+(p.precision==='landmark'?' landmark':''),iconSize:[28,28],html:String(p.number)});
        const title=p.device_type+' · '+p.id+' · '+p.address;
        const pin=L.marker(f.geometry.coordinates.slice().reverse(),{icon,title,alt:title,riseOnHover:true});
        pin.on('add',()=>{
            const node=pin.getElement();
            node.style.setProperty('--color',color(p));
            node.classList.toggle('chosen',selected===p.id);
        });
        pin.on('click',()=>selectFeature(f,false));
        pin.bindTooltip(esc(title),{direction:'top',offset:[0,-10]});
        markers.set(f.id,pin);
    }
    for(const m of markers.values())pins.addLayer(m); spread();
    requestAnimationFrame(arrangeLabels);
}
byId('viewToggle').onclick=()=>switchView(!document.body.classList.contains('table'));
function switchView(table){
    closeDetail();
    byId('viewToggle').textContent=table?'Карта':'Список';
    document.body.classList.toggle('table',table);
    byId('geo').setAttribute('aria-pressed',!table);
    byId('rows').setAttribute('aria-pressed',table);
    if(!table)map.invalidateSize({animate:false});
    render();
    if(wide()||!table)fitArea();
}
byId('geo').onclick=()=>switchView(false);
byId('rows').onclick=()=>switchView(true);

kind.onchange=()=>{render();fitArea()};

district.onchange=()=>{unplaced=false;render();fitArea()};
search.oninput=()=>{
    unplaced=false;
    render();
    fitArea();
};
for(const button of document.querySelectorAll('[data-mode]')){
    button.onclick=()=>{mode=button.dataset.mode;unplaced=false;render();fitArea()};
}
byId('missing').onclick=()=>{unplaced=!unplaced;render();fitArea()};
map.on('click',()=>closeDetail());
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!viewer.open&&selected)detail.querySelector('.close').click()});
matchMedia('(min-width:981px)').addEventListener('change',()=>{
    map.invalidateSize({animate:false});
    if(selected&&markers.has(selected)){
        if(wide()||!document.body.classList.contains('table'))centerSelected(markers.get(selected));
    }else fitArea();
});
fitArea();render();
