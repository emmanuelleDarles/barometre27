(async function(){const $=id=>document.getElementById(id), E=(tag,t,cl)=>{const e=document.createElement(tag);if(t!=null)e.textContent=t;if(cl)e.className=cl;return e}, link=(r)=>{const a=E('a','Publication originale','th-link');if(/^https:\/\//.test(r.source))a.href=r.source;return a}, key=r=>r.serie+'|'+r.vague, fmt=v=>Number(v).toLocaleString('fr-FR')+' %';try{const res=await fetch('/data/themes.json',{cache:'no-store'});if(!res.ok)throw Error('HTTP '+res.status);const data=await res.json(), rows=data.observations, waves=[...new Set(rows.map(key))].sort((a,b)=>b.split('|')[1].localeCompare(a.split('|')[1]));$('th-count').textContent=rows.length;$('th-waves').textContent=waves.length;$('th-inst').textContent=new Set(rows.map(r=>r.institut)).size;$('th-date').textContent=new Date(data.publication).toLocaleDateString('fr-FR');const option=(s,v,t)=>{const o=E('option',t);o.value=v;s.append(o)};for(const w of waves){const r=rows.find(x=>key(x)===w);option($('th-wave'),w,r.vague+' · '+r.institut+' · '+r.type)}for(const t of [...new Set(rows.map(r=>r.theme))].sort())option($('th-theme'),t,t);$('th-theme').value='Pouvoir d’achat';function draw(){const g=rows.filter(r=>key(r)===$('th-wave').value).sort((a,b)=>b.valeur-a.valeur);if(!g.length)return;const r=g[0];$('th-question').textContent=r.question;$('th-meta').textContent=[r.population,r.n?'n = '+r.n:'Effectif non renseigné',r.choix?r.choix+' réponses possibles':'Modalités à vérifier',r.terrain_debut?r.terrain_debut+' → '+r.terrain_fin:'Dates de terrain à compléter'].join(' · ');$('th-source').replaceChildren(link(r));$('th-bars').replaceChildren();for(const x of g){const d=E('div',null,'th-row'),line=E('div',null,'th-line'),track=E('div',null,'th-track'),fill=E('div',null,'th-fill');line.append(E('span',x.theme),E('strong',fmt(x.valeur)));fill.style.width=x.valeur+'%';track.append(fill);d.append(line,track);$('th-bars').append(d)}}
function history(){
    const out = $('th-history');
    out.replaceChildren();

    const groups = new Map();

    for(const r of rows.filter(
        r => r.theme === $('th-theme').value
    )){
        const k = r.serie + '|' + r.type;
        if(!groups.has(k)) groups.set(k, []);
        groups.get(k).push(r);
    }

    const NS = 'http://www.w3.org/2000/svg';

    function S(tag, attrs, text){
        const node = document.createElementNS(NS, tag);
        for(const [k,v] of Object.entries(attrs || {})){
            node.setAttribute(k, String(v));
        }
        if(text != null) node.textContent = text;
        return node;
    }

    const date = r => Date.parse(
        r.terrain_fin || r.vague + '-01'
    );

    const month = r => {
        const d = new Date(date(r));
        return d.toLocaleDateString('fr-FR',{
            month:'short',year:'2-digit',
            timeZone:'UTC'
        });
    };

    for(const source of groups.values()){

        const g = source.filter(r =>
            Number.isFinite(date(r)) &&
            r.valeur !== null &&
            r.valeur !== '' &&
            Number.isFinite(Number(r.valeur)) &&
            Number(r.valeur) >= 0 &&
            Number(r.valeur) <= 100
        ).sort((a,b) => date(a)-date(b));

        if(!g.length) continue;

        const a = E('article',null,'th-chart-card');

        a.append(
            E('h3',g[0].institut+' · '+g[0].type),
            E('p',g[0].question,'th-muted')
        );

        const latest = g[g.length-1];
        const first = g[0];

        const stats = E('div',null,'th-chart-stats');

        const current = E('div');
        current.append(
            E('small','Dernière mesure'),
            E('strong',fmt(latest.valeur))
        );
        stats.append(current);

        if(g.length > 1){
            const delta =
                Number(latest.valeur)-Number(first.valeur);

            const variation = E('div');
            variation.append(
                E('small','Variation sur la série'),
                E('strong',
                    (delta>0?'+':'')+
                    delta.toLocaleString('fr-FR',{
                        maximumFractionDigits:1
                    })+' pts'
                )
            );
            stats.append(variation);
        }

        const count = E('div');
        count.append(
            E('small','Observations'),
            E('strong',String(g.length))
        );
        stats.append(count);
        a.append(stats);

        const W=760,H=330;
        const L=58,R=28,T=25,B=55;
        const pw=W-L-R,ph=H-T-B;

        const xmin=date(first);
        const xmax=date(latest);

        const x=r => xmin===xmax
            ? L+pw/2
            : L+(date(r)-xmin)/(xmax-xmin)*pw;

        const y=v => T+ph*(1-Number(v)/100);

        const svg=S('svg',{
            viewBox:`0 0 ${W} ${H}`,
            role:'img',
            'aria-label':
                'Évolution : '+g[0].theme+
                ', '+g[0].institut
        });

        for(let v=0;v<=100;v+=20){

            svg.append(S('line',{
                x1:L,x2:W-R,
                y1:y(v),y2:y(v),
                stroke:'#dce5f0',
                'stroke-dasharray':'4 4'
            }));

            svg.append(S('text',{
                x:L-10,y:y(v)+4,
                'text-anchor':'end',
                fill:'#526781',
                'font-size':12
            },v+' %'));
        }

        const tickCount=Math.min(6,g.length);

        const indices=new Set();

        for(let i=0;i<tickCount;i++){
            indices.add(tickCount===1?0:
                Math.round(i*(g.length-1)/(tickCount-1))
            );
        }

        for(const i of indices){
            svg.append(S('text',{
                x:x(g[i]),
                y:H-24,
                'text-anchor':'middle',
                fill:'#526781',
                'font-size':12
            },month(g[i])));
        }

        if(g.length>1){
            svg.append(S('polyline',{
                points:g.map(r =>
                    `${x(r)},${y(r.valeur)}`
                ).join(' '),
                fill:'none',
                stroke:'#2347a5',
                'stroke-width':3,
                'stroke-linecap':'round',
                'stroke-linejoin':'round'
            }));
        }

        const info=E('p',
            latest.vague+' · '+fmt(latest.valeur),
            'th-chart-tooltip'
        );

        info.setAttribute('aria-live','polite');

        for(const r of g){

            const dot=S('circle',{
                cx:x(r),cy:y(r.valeur),
                r:5,
                fill:'#2347a5',
                stroke:'#ffffff',
                'stroke-width':2,
                tabindex:0,
                'aria-label':
                    r.vague+' : '+fmt(r.valeur)
            });

            const label =
                r.vague+' · '+fmt(r.valeur)+
                (r.n?' · n = '+r.n:'');

            dot.append(S('title',{},label));

            const show=()=>{
                info.textContent=label;
                dot.setAttribute('r','8');
            };

            const hide=()=>{
                dot.setAttribute('r','5');
            };

            dot.addEventListener('mouseenter',show);
            dot.addEventListener('mouseleave',hide);
            dot.addEventListener('focus',show);
            dot.addEventListener('blur',hide);
            dot.addEventListener('click',show);

            svg.append(dot);
        }

        const wrap=E('div',null,'th-chart-wrap');
        wrap.append(svg);
        a.append(wrap,info);

        const details=E('details');
        details.append(E('summary',
            'Consulter les observations et les sources'
        ));

        for(const r of g){
            const d=E('div',null,'th-chart-source');
            d.append(
                E('span',r.vague+' · '+fmt(r.valeur)),
                link(r)
            );
            details.append(d);
        }

        a.append(details);
        out.append(a);
    }

    if(!out.children.length){
        out.append(E('p',
            'Aucune observation disponible pour ce thème.'
        ));
    }
}

function library(){const q=$('th-search').value.toLowerCase(),out=$('th-library');out.replaceChildren();for(const w of waves){const g=rows.filter(r=>key(r)===w),r=g[0];if(!g.some(x=>[x.institut,x.question,x.theme,x.vague,x.type].join(' ').toLowerCase().includes(q)))continue;const a=E('article');a.append(E('strong',r.vague+' · '+r.institut),E('p',r.question),E('p',g.length+' mesures · '+(r.n?'n = '+r.n:'Effectif à compléter'),'th-muted'),link(r));out.append(a)}}$('th-wave').onchange=draw;$('th-theme').onchange=history;$('th-search').oninput=library;draw();history();library();$('th-status').textContent='Données chargées';}catch(e){$('th-status').textContent='Données indisponibles : '+e.message}})();
