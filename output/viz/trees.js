/* Question-type decision trees (output/thinking/trees.txt, written by Claude from all the thinking traces): for a kind
   of question, what to look at first and which method each situation calls for. A question belongs to a tree when one of
   its key methods is in the tree's scope. Each branch lists its methods and opens the questions that use them as a key
   method. Loaded after app.js, methods.js and thinking.js. */
const TV = { cur: null, open: new Set(), nolist: false, mode: 'type', last: {} };  // cur: "type:id" | "tree:id"; mode: the list shown
try { TV.nolist = localStorage.getItem('math2viz.dtNoList') === '1'; } catch (e) { /* default */ }
const treeQs = (t, pool = F) => pool.filter(q => inKind(q, t));
// subject of a tree: the method group of its first scope entry
const treeGroup = t => { if (t.type) return t.sub; const m = (D.methods || []).find((x, i) => inScope(i, t.sc)); return m ? m.g : ''; };

function renderTreeList() {
  const el = $('#trList'), list = TV.mode === 'tree' ? TREES : TYPES;
  let g = null, html = '';
  for (const t of list) {
    const gr = treeGroup(t);
    if (gr !== g) { g = gr; html += `<div class="qyr">${esc(gr)}</div>`; }
    const n = treeQs(t).length, pr = treeProgress(t), key = kindKey(t);
    html += `<div class="qrow dt-row${key === TV.cur ? ' cur' : ''}" data-tsel="${key}"><div class="h"><b>${esc(t.n)}</b>
      <span class="muted small">${pr.done ? `${pr.done}/` : ''}${n} 题</span>${t.type || t.r.length ? '' : '<span class="badge muted">待写</span>'}</div>
      ${pr.done ? progBar(pr) : ''}</div>`;
  }
  const modes = [['type', '解题骨架', `按题目问什么分的 ${TYPES.length} 类，每类一页`], ['tree', '决策树', `按方法分的 ${TREES.length} 棵树`]];
  el.innerHTML = `<div class="ctl"><span class="seg">${modes.map(([k, l, ti]) => `<button class="small${k === TV.mode ? ' on' : ''}" data-dtmode="${k}" title="${ti}">${l}</button>`).join('')}</span></div>
    <div class="lst">${html || '<p class="muted small" style="padding:6px 12px">还没有内容。</p>'}</div>`;
}
// branchQs (thinking.js): the tree's questions using one of the branch's methods as a key method, newest first
const trMark = id => { const s = trState(id); return s ? `<span class="tr-${s}">${s === 'ok' ? '✓' : '✗'}</span>` : ''; };
const prText = pr => pr.done ? `<span class="dt-pr" title="已练 ${pr.done} / ${pr.n}，全对 ${pr.ok}">${pr.done}/${pr.n}${pr.bad ? ` <i class="tr-bad">✗${pr.bad}</i>` : ''}</span>` : '';
function nodesHtml(t, nodes, path) {
  return nodes.map((x, i) => {
    const p = path + '.' + i;
    if (x.q != null) return `<div class="dt-node"><div class="dt-q">${tx(x.q)}</div><div class="dt-brs">${nodesHtml(t, x.b, p)}</div></div>`;
    const qs = x.m.length ? branchQs(t, x) : [];
    const open = TV.open.has(p), pr = qs.length ? treeProgress(t, x) : null;
    return `<div class="dt-br${x.s.length ? ' has-sub' : ''}">
      <div class="dt-bh"${qs.length ? ` data-bopen="${p}" title="${open ? '收起' : '看真题'}"` : ''}>
        <span class="dt-w">${tx(x.w)}</span>
        ${x.m.map(mi => `<a class="mtag core" data-method="${D.methods[mi].id}">${esc(D.methods[mi].n)}</a>`).join('')}
        ${qs.length ? `<span class="dt-n${open ? ' on' : ''}">${qs.length} 题 ${open ? '▴' : '▾'}</span>${prText(pr)}` : ''}</div>
      ${x.no ? `<div class="dt-no">${tx(x.no)}</div>` : ''}
      ${open ? `<div class="dt-qs">${qs.map(q => `<div class="dt-qi${q.id === TV.hl ? ' hl' : ''}" data-q="${q.id}"><span class="dt-qh">${q.y}·${esc(q.lb)}</span><span class="stem">${stemHtml(q)}</span>
        ${starBtn(q.id)}${trMark(q.id)}${q.th ? `<a class="dt-tr" data-train="${kindKey(t)}|${q.id}" title="按这棵树的顺序，从这道题开始练">练 ›</a>` : ''}</div>`).join('')}</div>` : ''}
      ${x.s.length ? `<div class="dt-sub">${nodesHtml(t, x.s, p)}</div>` : ''}</div>`;
  }).join('');
}
/* ---------- 解题骨架 ---------- */
// A skeleton page (output/thinking/guides.txt, written by Claude after reading every question of the kind): the stages
// such a question goes through, the forms its conclusion takes and how each is handled, a few questions laid out on
// the same stages, look-alikes told apart. Shown in front of the tree for the kinds that have one; its groups are
// also the practice order of the kind (treeSeq).
const gtx = s => tx(s).replace(/\[\[([\w-]+)\]\]/g, (m, id) => { const q = qById['math2-' + id]; return q ? `<a data-q="${q.id}">${q.y}·${esc(q.lb)}</a>` : m; });
const gq = ([id, part]) => { const q = qById[id]; return q ? `<a class="g-q${id === TV.hl ? ' hl' : ''}" data-q="${id}" title="看这道题">${q.y}·${esc(q.lb)}${part ? `<small>${esc(part)}</small>` : ''}${trMark(id)}</a>` : ''; };
const G_CHIPS = 12;  // question chips shown per group before "还有 N 题"
const gList = (it, cls = '') => it.length ? `<ul class="g-it ${cls}">${it.map(x => `<li>${gtx(x)}</li>`).join('')}</ul>` : '';
function guideHtml(t, g) {
  let vk = 0;
  const secs = g.secs.map(s => {
    const head = s.t ? `<h2 class="g-h">${gtx(s.t)}</h2>` : '';
    if (s.k === 'var') return `${head}${s.lead ? `<p class="g-lead">${gtx(s.lead)}</p>` : ''}${s.items.map(v => {
      const k = vk++, first = v.q.map(x => x[0]).find(id => qById[id] && qById[id].th);
      return `<div class="g-var" data-gv="g${k}"><div class="g-vt">${gtx(v.t)}</div>${v.how ? `<div class="g-how">${gtx(v.how)}</div>` : ''}
        ${gList(v.it)}${gList(v.warn, 'warn')}
        <div class="g-qs${v.q.length > G_CHIPS + 3 ? ' cut' : ''}">${v.q.map(gq).join('')}${v.q.length > G_CHIPS + 3 ? `<a class="g-more" data-gmore>还有 ${v.q.length - G_CHIPS} 题 ▾</a>` : ''}${first ? `<a class="g-go" data-train="${kindKey(t)}|${first}" title="从这一种的第一道题开始细练">练这一种 ›</a>` : ''}</div></div>`;
    }).join('')}`;
    if (s.k === 'ex') return `${head}${s.items.map(x => {
      const q = qById[x.q];
      return !q ? '' : `<div class="g-ex"><div class="g-exh">${gq([q.id, ''])}<b>${gtx(x.t)}</b></div>
        <div class="g-stem tex" data-q="${q.id}" title="看这道题">${stemHtml(q)}</div>
        <div class="g-st">${x.st.map((v, i) => `<span class="g-sn s${i}">${esc((g.sk[i] || {}).n || '')}</span><span>${gtx(v)}</span>`).join('')}</div></div>`;
    }).join('')}`;
    if (s.k === 'cmp') return `${head}${s.items.map(x => `<div class="g-cmp"><div class="g-vt">${gtx(x.t)}</div>
        <div class="g-rows">${x.rows.map(([id, part, text]) => `${gq([id, part])}<span>${gtx(text)}</span>`).join('')}</div>
        ${x.eq ? `<div class="g-eq">${gtx(x.eq)}</div>` : ''}</div>`).join('')}`;
    return `${head}${gList(s.it)}`;
  }).join('');
  return `${g.lead ? `<p class="g-top">${gtx(g.lead)}</p>` : ''}
    <div class="g-sk">${g.sk.map((st, i) => `<div class="g-stage"><span class="g-num s${i}">${i + 1}</span>
      <div class="g-sh"><b>${esc(st.n)}</b><span>${gtx(st.ask)}</span></div>${gList(st.it)}</div>`).join('')}</div>
    ${secs}`;
}
function renderTreeMain() {
  const el = $('#trMain');
  const t = kindByKey(TV.cur);
  if (!t) { el.innerHTML = '<p class="muted" style="text-align:center;margin-top:60px">从左侧选一类题。</p>'; return; }
  if (!t.type && WK.on && WK.tid === t.id) return renderWalk();
  const list = t.type ? TYPES : TREES;
  const qs = treeQs(t), pos = list.indexOf(t), pr = treeProgress(t), ws = t.type ? { n: 0, conf: [] } : walkStats(t);
  const resume = pr.done && pr.done < pr.n;
  const g = guideOf(t), guide = !!t.type;
  const top = `<div class="kpd-top"><button class="icon" data-dtlist title="收起或展开左侧列表（L）">${TV.nolist ? '☰ 列表' : '⇤ 收起列表'}</button>
      <span class="crumb muted small">${guide ? '解题骨架' : '决策树'} · ${esc(treeGroup(t))}</span>
      <span class="kp-nav"><button class="icon" data-dtstep="-1" ${pos > 0 ? '' : 'disabled'} title="上一类（K）">↑</button><span class="muted small">${pos + 1} / ${list.length}</span><button class="icon" data-dtstep="1" ${pos < list.length - 1 ? '' : 'disabled'} title="下一类（J）">↓</button></span></div>`;
  if (guide) {
    el.innerHTML = `<div class="kpd dtree guide">${top}<div class="th-col">
      <h1 class="kp-title">${esc(t.n)} <span class="muted small">${qs.length} 题</span></h1>
      ${g ? guideHtml(t, g) : '<p class="muted">这一类的骨架页还没写。</p>'}
      ${qs.some(q => q.th) ? `<div class="dt-go g-end"><button class="primary" data-dttrain="${kindKey(t)}" title="按这一页各组的顺序${resume ? '，从第一道没练过的题' : ''}开始，逐个决策点细练">${resume ? '继续细练' : pr.done ? '再细练一遍' : '按这一页的顺序细练'} →</button>
        ${pr.done ? `<span class="muted small">已练 ${pr.done} / ${pr.n}，全对 ${pr.ok}</span>${progBar(pr)}` : ''}</div>` : ''}
    </div></div>`;
  } else el.innerHTML = `<div class="kpd dtree">${top}
    <div class="th-col">
      <h1 class="kp-title">${esc(t.n)} <span class="muted small">${qs.length} 题</span></h1>
      ${t.ab ? `<p class="dt-ab">${tx(t.ab)}</p>` : ''}
      ${ws.n ? `<div class="dt-go"><button class="primary" data-dtwalk="${t.id}" title="只看题干，按这棵树一层层选到方法；整类题打乱顺序，没走对的先出">走树快练 →</button>
        ${ws.done ? `<span class="muted small">已走 ${ws.done} / ${ws.n}，走对 ${ws.ok}</span>${progBar(ws)}` : '<span class="muted small">只看题干，判断它该走树上的哪一支，十几秒一题</span>'}</div>` : ''}
      ${qs.some(q => q.th) ? `<div class="dt-go"><button data-dttrain="${kindKey(t)}" title="按树的顺序${resume ? '，从第一道没练过的题' : ''}开始，逐个决策点细练">${resume ? '继续细练' : pr.done ? '再细练一遍' : '逐题细练'} →</button>
        ${resume ? `<button class="small" data-dttrain0="${kindKey(t)}">从头练</button>` : ''}
        ${pr.done ? `<span class="muted small">已练 ${pr.done} / ${pr.n}，全对 ${pr.ok}${pr.dn ? `，决策选对 ${Math.round(pr.dr / pr.dn * 100)}%` : ''}</span>${progBar(pr)}` : '<span class="muted small">从第一个分支的第一道题开始，逐题往下练</span>'}</div>` : ''}
      ${t.r.length ? `<div class="dt-tree">${nodesHtml(t, t.r, 'r')}</div>` : '<p class="muted">这棵树还没写。</p>'}
      ${t.pit.length ? `<details class="th-fold" open><summary>常见误入 <span class="n">${t.pit.length}</span></summary><ul class="th-traps">${t.pit.map(p => `<li>${tx(p)}</li>`).join('')}</ul></details>` : ''}
      ${ws.conf.length ? `<details class="th-fold" open><summary>我走树时常错的判断 <span class="n">${ws.conf.length}</span></summary><ul class="th-traps">${confHtml(t, ws, 5)}</ul></details>` : ''}
    </div></div>`;
  math(el);
  $$('#trList .qrow.cur').forEach(r => r.classList.remove('cur'));
  const row = $(`#trList .qrow[data-tsel="${kindKey(t)}"]`);
  if (row) { row.classList.add('cur'); row.scrollIntoView({ block: 'nearest' }); }
}
window.renderTrees = function (arg) {
  const t = arg && kindByKey(arg);
  if (t && kindKey(t) !== TV.cur) { TV.cur = kindKey(t); TV.open.clear(); TV.hl = null; }
  if (!kindByKey(TV.cur)) { const f = TYPES[0] || TREES[0]; TV.cur = f ? kindKey(f) : null; }
  const cur = kindByKey(TV.cur);
  if (cur) { TV.mode = cur.type ? 'type' : 'tree'; TV.last[TV.mode] = TV.cur; }
  if (WK.on && 'tree:' + WK.tid !== TV.cur) WK.on = false;  // another page was opened: the round ends
  renderTreeList();
  renderTreeMain();
};
// from the training page: show the tree with the question's branch open and the question highlighted
window.treeFocus = function (key, path, qid) {
  const t = kindByKey(key);
  if (!t) return;
  key = kindKey(t);
  TV.cur = key; TV.open.clear(); TV.hl = qid;
  const guide = !!t.type;
  if (path && !guide) TV.open.add(path);
  if (location.hash === '#trees/' + encodeURIComponent(key)) renderTrees(key); else go('trees', key);
  setTimeout(() => {
    const r = guide ? $(`#trMain [data-gv="${path}"]`) : $('#trMain .dt-qi.hl') || (path && $(`#trMain [data-bopen="${path}"]`));
    if (r) r.scrollIntoView({ block: 'center' });
  }, 30);
};
function treeStep(d) {
  const list = TV.mode === 'tree' ? TREES : TYPES, i = list.findIndex(t => kindKey(t) === TV.cur) + d;
  if (i >= 0 && i < list.length) go('trees', kindKey(list[i]));
}
function treeListToggle(show) {
  TV.nolist = !show;
  try { localStorage.setItem('math2viz.dtNoList', TV.nolist ? '1' : '0'); } catch (e) { /* ignore */ }
  $('#v-trees').classList.toggle('nolist', TV.nolist);
  const b = $('#trMain [data-dtlist]'); if (b) b.textContent = TV.nolist ? '☰ 列表' : '⇤ 收起列表';
}
/* ---------- 走树快练 ---------- */
// Walk the tree on one question after another: only the stem, then the tree's own questions level by level down to a
// branch, where the method is shown — seconds per question, the whole kind in random order. An option is right when it
// is, or leads to, a branch naming one of the question's key methods (several key methods: several right branches).
const WK = { on: false, tid: null, ids: [], i: 0, acc: null, levels: [], leaf: null, miss: [], n: 0, ok: 0 };
let WALK = {};  // 'tree|question' -> {ok: 1 | 0, t: time, m: [[right path, picked path]]}; this browser only
try { WALK = JSON.parse(localStorage.getItem('math2viz.walk') || '{}'); } catch (e) { /* none */ }
const saveWalk = () => { try { localStorage.setItem('math2viz.walk', JSON.stringify(WALK)); } catch (e) { /* storage unavailable */ } };
const WK_NONE = '#none';  // path suffix of "none of these" below a branch that has a method of its own
const wkTree = () => TREES.find(t => t.id === WK.tid);
// every branch of a tree by path (the paths of nodesHtml and treeSeq), with what brLabel needs
const WKI = new Map();
function wkIndex(t) {
  if (WKI.has(t.id)) return WKI.get(t.id);
  const brs = new Map();
  const walk = (nodes, path, crumbs, ask) => nodes.forEach((x, i) => {
    const p = path + '.' + i;
    if (x.q != null) return walk(x.b, p, crumbs, x.q);
    brs.set(p, { p, x, w: x.w, m: x.m, no: x.no, crumbs, ask });
    walk(x.s, p, [...crumbs, x.w], ask);
  });
  walk(t.r, 'r', [], '');
  WKI.set(t.id, brs);
  return brs;
}
// the question asked at the root or below a branch: its options, plus "none of these" when the branch has its own method
function wkLevel(t, parent) {
  const nodes = parent ? parent.x.s : t.r, qi = nodes.findIndex(x => x.q != null);
  if (qi < 0) return null;
  const base = `${parent ? parent.p : 'r'}.${qi}`;
  return { ask: nodes[qi].q, opts: nodes[qi].b.map((x, i) => wkIndex(t).get(`${base}.${i}`)), parent, none: !!(parent && parent.m.length) };
}
const wkNone = lv => (lv.opts.every(o => /^(能|是|有)$/.test(o.w.trim())) && { 能: '不能', 是: '不是', 有: '没有' }[lv.opts[0].w.trim()]) || '都不是';
const wkNames = lv => lv.opts.map(o => o.w).concat(lv.none ? [wkNone(lv)] : []);
function wkLabel(t, p) {
  const none = p.endsWith(WK_NONE), b = wkIndex(t).get(none ? p.slice(0, -WK_NONE.length) : p);
  return !b ? '' : none ? `${brLabel(b)} › ${wkNone(wkLevel(t, b))}` : brLabel(b);
}
// the branches naming the question's key methods; a branch is dropped when another names all of its hits and more
// (key methods 泰勒 + 定参数: the branch with both, not the branches with one of them)
function wkAcc(t, q) {
  const core = (q.me || []).filter(m => m[1]).map(m => m[0]);
  const hits = [...wkIndex(t).values()].map(b => [b.p, b.m.filter(mi => core.includes(mi))]).filter(x => x[1].length);
  return new Set(hits.filter(([, h]) => !hits.some(([, o]) => o.length > h.length && h.every(mi => o.includes(mi)))).map(x => x[0]));
}
const wkLeads = p => [...WK.acc].some(a => a === p || a.startsWith(p + '.'));
const wkPool = t => F.filter(q => inTree(q, t) && wkAcc(t, q).size);
// walked / walked right in the current filter, and the judgments most often missed: [[right path, picked path, times]]
function walkStats(t) {
  const ids = wkPool(t).map(q => q.id), conf = new Map();
  let done = 0, ok = 0;
  for (const id of ids) {
    const r = WALK[`${t.id}|${id}`];
    if (!r) continue;
    done++; ok += r.ok;
    for (const [a, b] of r.m || []) conf.set(a + '>' + b, (conf.get(a + '>' + b) || 0) + 1);
  }
  return { n: ids.length, done, ok, bad: done - ok, conf: [...conf].sort((a, b) => b[1] - a[1]).map(([k, n]) => [...k.split('>'), n]) };
}
const confHtml = (t, st, top) => st.conf.slice(0, top).map(([a, b, n]) => `<li>应走「${tx(wkLabel(t, a))}」，选成了「${tx(wkLabel(t, b))}」${n > 1 ? ` <span class="th-step">×${n}</span>` : ''}</li>`).join('');
function wkStart() {
  const t = wkTree(), q = qById[WK.ids[WK.i]];
  WK.acc = wkAcc(t, q); WK.levels = [wkLevel(t, null)]; WK.leaf = null; WK.miss = []; WK.fresh = true;
}
// start a round on a tree: questions not yet walked right first, random within; only = 'wrong' for the missed ones
window.walkTree = function (tid, only) {
  const t = TREES.find(x => x.id === tid);
  if (!t) return;
  const rec = q => WALK[`${tid}|${q.id}`];
  const qs = wkPool(t).filter(q => only !== 'wrong' || (rec(q) && !rec(q).ok));
  if (!qs.length) return;
  Object.assign(WK, { on: true, tid, i: 0, n: 0, ok: 0 });
  WK.ids = shuffle(qs.map(q => q.id)).sort((a, b) => +!!(rec(qById[a]) || {}).ok - +!!(rec(qById[b]) || {}).ok);
  wkStart();
  if (TV.cur !== 'tree:' + tid || VIEW !== 'trees') { TV.cur = 'tree:' + tid; go('trees', TV.cur); }
  renderTrees();
};
function wkPick(k) {  // k: an option, or opts.length for "none of these"
  const t = wkTree(), lv = WK.levels[WK.levels.length - 1];
  if (WK.leaf || !lv || lv.pick != null || k < 0 || k >= lv.opts.length + lv.none) return;
  const none = lv.opts.length, path = i => i === none ? lv.parent.p + WK_NONE : lv.opts[i].p;
  lv.right = lv.opts.map((o, i) => (wkLeads(o.p) ? i : -1)).filter(i => i >= 0);
  lv.ok = k === none ? !lv.right.length : lv.right.includes(k);
  lv.pick = k;
  lv.go = lv.ok ? k : lv.right.length ? lv.right[0] : none;  // a wrong pick is shown, then the walk goes on down the right branch
  if (!lv.ok) WK.miss.push([path(lv.go), path(k)]);
  const br = lv.go === none ? null : lv.opts[lv.go], next = br && wkLevel(t, br);
  if (next) WK.levels.push(next);
  else {
    WK.leaf = br || lv.parent;
    WK.n++; WK.ok += !WK.miss.length;
    WALK[`${t.id}|${WK.ids[WK.i]}`] = { ok: +!WK.miss.length, t: Date.now(), m: WK.miss };
    saveWalk();
  }
  renderWalk();
}
function wkNext() {
  if (!WK.leaf) return;
  WK.i++;
  if (WK.i < WK.ids.length) wkStart(); else WK.leaf = null;
  renderWalk();
}
function wkExit() { WK.on = false; renderTrees(); }
function renderWalk() {
  const el = $('#trMain'), t = wkTree(), q = qById[WK.ids[WK.i]], st = walkStats(t);
  const pos = Math.min(WK.i + (WK.leaf ? 1 : 0), WK.ids.length);
  const top = `<div class="kpd-top"><button class="icon" data-wexit title="回到决策树（Esc）">← 决策树</button>
      <span class="crumb muted small">走树快练 · ${esc(t.n)}</span>${q ? starBtn(q.id, ' 标记') : ''}</div>`;
  const meta = `<div class="wk-prog" title="这一轮的进度"><i style="width:${WK.ids.length ? pos / WK.ids.length * 100 : 0}%"></i></div>
    <div class="wk-meta"><span>第 <b>${Math.min(WK.i + 1, WK.ids.length)}</b> / ${WK.ids.length} 题</span><span>这一轮走对 <b>${WK.ok}</b> / ${WK.n}</span>
      <span class="wk-all">这一类已走对 ${st.ok} / ${st.n}${progBar(st)}</span></div>`;
  if (!q) {  // the round is over
    el.innerHTML = `<div class="kpd dtree wk">${top}<div class="th-col">${meta}
      <div class="wk-done"><div class="wk-big">${WK.ok}<small> / ${WK.n}</small></div>
        <div class="muted">这一轮走完了${WK.n ? `，走对 ${Math.round(WK.ok / WK.n * 100)}%` : ''}</div></div>
      ${st.conf.length ? `<div class="wk-card"><div class="th-k">最常走错的判断</div><ul class="th-traps">${confHtml(t, st, 6)}</ul></div>` : ''}
      <div class="th-go"><button class="primary" data-wagain>再来一轮</button>
        ${st.bad ? `<button data-wagain="wrong">只重走走错的（${st.bad}）</button>` : ''}<button data-wexit>回到决策树</button></div></div></div>`;
    math(el);
    return;
  }
  // the walk as a trail: answered levels one line each, the open level with its options, the leaf with the method
  const dot = (c, g) => `<span class="wk-dot ${c}">${g}</span>`;
  const levels = WK.levels.map((lv, k) => {
    const names = wkNames(lv);
    if (lv.pick == null) return `<div class="wk-node cur">${dot('cur', k + 1)}<div class="th-ask">${tx(lv.ask)}</div>
      <div class="th-opts">${names.map((w, i) => `<button class="th-opt" data-wpick="${i}"><span class="key">${i + 1}</span><span class="th-l">${tx(w)}</span></button>`).join('')}</div></div>`;
    const also = lv.right.filter(i => i !== lv.go).map(i => names[i]);
    return `<div class="wk-node ${lv.ok ? 'ok' : 'bad'}">${dot(lv.ok ? 'ok' : 'bad', lv.ok ? '✓' : '✗')}<div class="wk-q">${tx(lv.ask)}</div>
      <div class="wk-a">${tx(names[lv.go])}</div>
      ${lv.ok ? '' : `<div class="wk-miss">你选的是：<s>${tx(names[lv.pick])}</s></div>`}
      ${also.length ? `<div class="wk-also">也可以走：${also.map(tx).join('；')}</div>` : ''}</div>`;
  }).join('');
  let end = '';
  if (WK.leaf) {
    const fb = WK.leaf, idx = wkIndex(t), miss = WK.miss.length;
    const cues = (q.me || []).filter(m => m[1] && fb.m.includes(m[0]));
    const others = [...new Set([...WK.acc].filter(p => p !== fb.p).map(p => brLabel(idx.get(p))))];
    end = `<div class="wk-node leaf">${dot(miss ? 'bad' : 'ok', '◆')}<div class="wk-q">${miss ? `走错 ${miss} 步，这道题应该落到` : '走对了，落到'}</div>
      <div class="wk-leaf${miss ? ' bad' : ''}">
        <div class="wk-ms">${fb.m.map(mi => `<a class="mtag core" data-method="${D.methods[mi].id}" title="打开方法页">${esc(D.methods[mi].n)}</a>`).join('')}</div>
        ${fb.no ? `<div class="wk-no">${tx(fb.no)}</div>` : ''}
        ${cues.map(m => `<div class="wk-cue"><b>这道题的信号</b>${fmtStep(m[3])}</div>`).join('')}
        ${others.length ? `<div class="wk-cue"><b>也对应</b>${others.map(tx).join('；')}</div>` : ''}</div>
      <div class="th-go"><button class="primary" data-wnext>${WK.i < WK.ids.length - 1 ? '下一题 →' : '看这一轮的结果 →'}</button><span class="muted small">Enter</span>
        <span class="wk-more">${q.th ? `<button class="small" data-train="${kindKey(t)}|${q.id}" title="在思路训练里逐个决策点练这道题">细练这道题</button>` : ''}<button class="small" data-q="${q.id}">完整解答</button></span></div></div>`;
  }
  el.innerHTML = `<div class="kpd dtree wk">${top}<div class="th-col">${meta}
    <div class="wk-stem"><div class="th-qh">${q.y} 年 第 ${esc(q.lb)} 题 · ${TYPE[q.ty]}题</div>${stemBlock(q)}</div>
    <div class="wk-trail">${levels}${end}</div>
    ${WK.fresh && !WK.n ? '<p class="th-note">只看题干，按数字键选这道题在树上该走哪一支。选错会标出来，然后沿正确的分支继续。</p>' : ''}</div></div>`;
  math(el);
  if (WK.fresh) { WK.fresh = false; el.scrollTop = 0; }
  else { const last = el.querySelector('.wk-node.leaf') || el.querySelector('.wk-node.cur'); if (last) last.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
}

$('#trList').addEventListener('click', e => {
  const m = e.target.closest('[data-dtmode]');
  if (m) {  // the other list: back to the page last open in it
    const list = m.dataset.dtmode === 'tree' ? TREES : TYPES, key = TV.last[m.dataset.dtmode] || (list[0] && kindKey(list[0]));
    if (key) go('trees', key);
    return;
  }
  const r = e.target.closest('[data-tsel]'); if (r) go('trees', r.dataset.tsel);
});
$('#trMain').addEventListener('click', e => {
  const wp = e.target.closest('[data-wpick]'); if (wp) return wkPick(+wp.dataset.wpick);
  if (e.target.closest('[data-wnext]')) return wkNext();
  if (e.target.closest('[data-wexit]')) return wkExit();
  const wa = e.target.closest('[data-wagain]'); if (wa) return walkTree(WK.tid, wa.dataset.wagain);
  const dw = e.target.closest('[data-dtwalk]'); if (dw) return walkTree(dw.dataset.dtwalk);
  const tr = e.target.closest('[data-dttrain], [data-dttrain0]');
  if (tr) {
    const tid = tr.dataset.dttrain || tr.dataset.dttrain0;
    if (tr.dataset.dttrain0) { const seq = treeSeq(kindByKey(tid)); return trainTree(tid, seq[0] && seq[0].id); }
    return trainTree(tid);
  }
  if (e.target.closest('a, [data-q]')) return;
  const b = e.target.closest('[data-bopen]');
  if (b) { const p = b.dataset.bopen; if (TV.open.has(p)) TV.open.delete(p); else TV.open.add(p); const sc = $('#trMain').scrollTop; renderTreeMain(); $('#trMain').scrollTop = sc; return; }
  const st = e.target.closest('[data-dtstep]'); if (st) return treeStep(+st.dataset.dtstep);
  const gm = e.target.closest('[data-gmore]'); if (gm) { gm.parentNode.classList.remove('cut'); gm.remove(); return; }
  if (e.target.closest('[data-dtlist]')) treeListToggle(TV.nolist);
});
document.addEventListener('click', e => { const a = e.target.closest && e.target.closest('[data-kind]'); if (a) { closeModal(); go('trees', a.dataset.kind); } });
$('#v-trees').classList.toggle('nolist', TV.nolist);
addEventListener('keydown', e => {
  if (VIEW !== 'trees' || e.ctrlKey || e.metaKey || e.altKey || !$('#modal').hidden) return;
  if (e.target.closest && e.target.closest('input, select, textarea, [contenteditable]')) return;
  const k = e.key.toLowerCase();
  if (WK.on) {  // a round: digits pick, Enter goes on, Esc leaves
    if (/^[1-9]$/.test(e.key)) { e.preventDefault(); wkPick(+e.key - 1); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); wkNext(); }
    else if (e.key === 'Escape') wkExit();
    return;
  }
  if (k === 'j' || e.key === 'ArrowDown') { e.preventDefault(); treeStep(1); }
  else if (k === 'k' || e.key === 'ArrowUp') { e.preventDefault(); treeStep(-1); }
  else if (k === 'l') treeListToggle(TV.nolist);
});
if (VIEW === 'trees') route();
