# Understanding Layer · 产品与实现设计

**设计稿 v0.2 · 2026-12-01**\
**当前决定：以 Codex 为默认宿主，发布一个可按个人或项目安装的 Agent Skill，随包带一个本地脚本，用 Markdown 保存各项目自己的功能历史。**

## 1. 开发者什么时候会用它

一个人交给 agent 一个需求时，通常知道自己想要什么。接下来几轮修复可能都发生在不同的聊天里。等功能能跑、准备交付时，他还记得期望的结果，却说不清这次测了什么。下个月再改这个功能，他还得重新找上次为什么这么做。

Understanding Layer 服务这两个时刻。**交付时**，开发者在原来的回答里就能看懂行为变化、验证结果和影响交付的缺口。**再次维护时**，从功能名就能找到当前行为和来历。想判断修法时再展开取舍，投入多少注意力由开发者当场决定。定位故障和执行测试仍可交给 agent。

## 2. 开发者看到什么

| 入口 | 开发者想知道什么 | 第一次看到什么 |
| --- | --- | --- |
| agent 的完成回复 | 这次能交付吗？ | 一两句交付摘要，加一个功能记录链接 |
| 一份功能记录 | 现在怎么跑？为什么会变成这样？ | 当前行为、关键边界，下面按时间列出重要变更 |
| 一次变更的详情 | 这个修法靠不靠谱？ | 改了哪条路径、为何这样改、证据覆盖到哪一步。需要时用具体输入走一遍 |

### 交付时

下面是虚构的支付重试示例。假定本次只验证了首次超时进入队列，回复可以写成这样：

> 已用模拟网关验证：首次支付超时后，订单仍在等待支付，并已进入重试队列。重试耗尽后能否通知用户，本次还没测到。〔订单支付 · 功能记录〕

摘要直接替换原有的“已完成，测试通过”。通常给出一项最影响交付判断的边界。若有多项验收失败，都应明说。发现需求本身有歧义时，问具体的业务问题，例如“网关还没确认扣款时，用户可以再次发起支付吗？”格式调整和内部重命名可以正常收尾。

### 隔几周回来看

可以点原回复里的链接、在编辑器里打开记录，也可以开新会话问“订单支付现在怎么处理超时？”以下是同一功能经历两次变更后，开发者打开记录会读到的内容。日期和结果均为示意。

> **订单支付**\
> **现在怎么跑**　首次超时后订单继续等待，后台最多重试三次。重试耗尽后会调用通知服务。这里的测试用的是模拟网关和模拟通知服务。\
> **11 月 28 日 · 修复漏发通知**　原来的收尾路径只更新订单状态。有一次模拟测试覆盖了三次重试均超时，观察到通知服务收到一次调用。真实消息送达仍未验证。\
> **11 月 20 日 · 引入自动重试**　为避免一次网关超时就结束支付，改为后台重试。当天验证了首次入队，耗尽后的通知当时没有覆盖。

每次变更标题都能定位到同一文件中的详情。这样既能看到今天的结论，也能看出 11 月 20 日交付时手上有哪些证据。历史中的错误结论用后续条目更正，保留当时的依据。

## 3. 选择 Skill、脚本与 Markdown 的理由

| 方案 | 在这个产品里的用途 | 首版决定 |
| --- | --- | --- |
| 项目规则 + 模板 | 提醒 agent 在开发前回读、收尾时记录 | 放一条简短入口规则。安装包承载完整工作流，便于升级 |
| Agent Skill | 告诉 agent 何时记录、怎样找回同一功能、怎样根据证据写交付摘要。可随附模板和脚本 | **开发者安装的产品**。[Agent Skills 规范](https://agentskills.io/specification) |
| 本地脚本 | 查找功能、检查输入、防重复写入、生成稳定的文件链接 | **随 Skill 分发**，选 Python 3 标准库实现，供 agent 调用 |
| MCP server | 通过统一的工具或资源接口，让不同客户端接入同一份记录 | 等出现无法直接读取项目文件的客户端，或确实要共享远端历史时，再给同一套读写逻辑加适配层。[MCP 架构说明](https://modelcontextprotocol.io/docs/learn/architecture) |
| 网页或 IDE 扩展 | 在复杂变更里并排查看输入、状态和对应代码 | 先让 Markdown 详情可用。若实际使用中反复需要逐步走读，再复用附录的页面原型 |

默认使用本地 Codex 和 Python 3.9+。个人用户可在 Codex 里用 `$skill-installer` 安装仓库中的 Skill。团队可将 Skill 放在项目的 `.agents/skills/understanding-layer/`，也可用项目安装脚本把一条启用规则合入 `AGENTS.md`。Codex 可按描述选用 Skill，也支持显式引用 `$understanding-layer`。每次写入都以当前业务项目为根目录。[安装说明](../README.zh-CN.md#安装到-codex) · [Codex Skills 指南](https://developers.openai.com/codex/skills/)

建议的启用规则：

> 修改功能前，用 understanding-layer 找到已有功能记录。完成有用户可见影响的变更，或改变重要实现取舍后，用它更新记录并在最终回复中给出验证依据。用户追问功能来历时也可调用。

## 4. 一次任务如何留下历史

1. **开工时找功能。** 用用户的用词、已有别名或需求编号找记录。功能 ID 跨聊天复用，例如“支付超时”和“重试耗尽”都可以归入 `order-payment`。新功能先记下用户原话中可验收的结果；用户后来改了目标，再把原因记进历史。
2. **开发时沿用项目现有验证方式。** Agent 可运行已有测试、观察界面或读取对应版本的 CI 结果。记录“给了什么输入、实际看到什么”。走读代码得到的结论另行标明。
3. **收尾时保存一次有意义的变化。** 用户可见行为、验收边界或重要实现取舍改变时，更新“现在怎么跑”，追加一条“为什么改”。同一修复里的尝试和撤销合成一条。一次改动涉及两个功能时，在主要功能记录中保留详情，在另一份记录里引用它。
4. **保存成功后把链接带回聊天。** 开发者无需填表或点“已阅”。若一次漏记，之后可以根据差异、测试和已有记录补录，标明依据。没有留下来的理由写“当时原因未知”。

同名候选优先按已有需求编号、入口和历史改动定位。只有归属会实质改变记录且现有信息不足时，才询问开发者。旧项目从第一次被触及的功能开始建档，历史从可追溯的位置起算。

## 5. 数据与脚本

```text
.agents/skills/understanding-layer/
  SKILL.md                    工作流程和触发条件
  scripts/feature_record.py   本地读写和校验
  assets/feature.md           功能记录模板

.understanding/features/
  order-payment.md            可直接阅读、搜索和随代码提交的功能记录
```

每个功能一份 Markdown，文件名使用稳定 ID。文件头保存 ID、显示名称和别名。正文先写验收目标、当前行为和关键边界，随后每次重要变更使用一个带固定锚点的小节。小节保存日期、变更 ID、行为变化、原因和对应版本。测试依据、替代方案或数据走读只在有内容时加入。详细测试输出可留在已有测试报告或 CI，记录中保存场景、结果和可追溯引用。

脚本先实现两个操作，接口供 agent 使用：

| 操作 | 输入 | 输出与约定 |
| --- | --- | --- |
| `find` | 功能名、别名或需求编号 | 返回候选功能的名称、稳定 ID 和文件路径。Agent 直接读取选中的 Markdown |
| `record` | 功能 ID、变更 ID、开始编辑时的记录版本、更新后的当前行为、本次变更和证据 | 初次建档或原子更新，返回功能文件和变更锚点。同一变更重复提交同样内容只写一次；文件已被其他会话修改时先重读，再合并本次变化 |

**证据随场景和版本保存。** 记录本次使用的测试或操作、被测代码版本，以及实际观察到的断言或输出。未提交的改动用工作区快照标识。证据可以来自本次真实工具输出或对应版本的测试报告；脚本负责检查引用和字段，agent 负责核对断言。只有命令、没有运行结果时写“未验证”。运行失败要展示失败结果。只测了新版就只描述新版；声称前后均已实测需要两边各有记录。下次触及同一路径时沿用原验证日期，重新执行后才能标作本次验证。

功能记录可随功能代码一起纳入 Git，换分支或开新会话仍可回查。试用范围是个人开发者的本地项目。

## 6. 开发顺序与试用验收

| 顺序 | 交付物 | 验收办法 |
| --- | --- | --- |
| 1 · 跑通一次交付 | Skill、模板、项目启用规则、两个脚本操作 | 让 agent 完成一个小需求。只看完成回复，开发者能说清改了什么、实际测了什么、还缺哪项关键验证。链接能打开实际记录 |
| 2 · 验证跨会话历史 | 查找别名、追加变更、详情锚点、防重复和冲突检测 | 换会话修同一功能两次，再开空白会话按功能名追问。能找到一份记录、两个修复的原因及各自证据；重试写入没有重复条目 |
| 3 · 试用真实任务 | 在一个个人项目用一周，回看实际改动和对应记录 | 记下漏记、同一功能被拆开、证据夸大，以及摘要帮助发现交付缺口的实例。让开发者隔几天单靠功能名找回一次关键取舍 |

是否继续做图形界面，取决于开发者展开详情后有哪些问题仍然看不懂。是否增加宿主 hook，取决于项目规则启用后漏记是否反复发生。首轮衡量交付判断和历史回查是否成功，页面零点击也可能是一次成功使用。

---

## 附录 A · 支付重试的变更详情原型

以下保留 v0.1 的完整 HTML，用来讨论第三级入口“这次具体怎么改的”。其中的订单、代码、测试徽标和交互反馈都是演示数据。后续详情视图可复用行为对照表和具体订单走读；首版用 Markdown 提供同样的信息层次。原型中的预测题、理解评分和逐项风险确认属于早期交互探索。

````html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>变更理解页 · 订单支付重试</title>
<style>
:root{--bg:#f3f5f8;--surface:#fff;--ink:#1b2430;--muted:#5d6b7c;--line:#d9dfe7;--add-bg:#e3f4e8;--add:#17703a;--del-bg:#fbe6e4;--del:#a8261b;--warn-bg:#fff2d6;--warn:#8a5a00;--accent:#2f5bd8;--code:#eef1f5;
box-sizing:border-box;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#12161c;--surface:#1b222b;--ink:#e6ebf1;--muted:#93a1b2;--line:#2c3643;--add-bg:#173826;--add:#6fd596;--del-bg:#43201d;--del:#ff9b90;--warn-bg:#41330f;--warn:#f2c35c;--accent:#7f9dff;--code:#242d38}}
:root[data-theme="dark"]{--bg:#12161c;--surface:#1b222b;--ink:#e6ebf1;--muted:#93a1b2;--line:#2c3643;--add-bg:#173826;--add:#6fd596;--del-bg:#43201d;--del:#ff9b90;--warn-bg:#41330f;--warn:#f2c35c;--accent:#7f9dff;--code:#242d38}
html{scroll-padding-top:env(safe-area-inset-top,0px)}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.65 -apple-system,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif}
main{max-width:860px;margin:0 auto;padding:20px 16px 64px}
h1{font-size:22px;margin:0 0 4px;line-height:1.35}
h2{font-size:16px;margin:0 0 12px}
.sub{color:var(--muted);margin:0 0 16px}
section{background:var(--surface);border:1px solid var(--line);border-radius:10px;padding:16px;margin:14px 0}
.meter{display:flex;gap:14px;flex-wrap:wrap;font-size:13px;color:var(--muted)}
.meter b{color:var(--ink)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;min-width:560px;font-size:14px}
th,td{text-align:left;padding:9px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-weight:600;color:var(--muted);font-size:13px}
td.b{background:var(--del-bg);color:var(--del)}
td.a{background:var(--add-bg);color:var(--add)}
td.s{color:var(--muted)}
.tag{display:inline-block;font-size:12px;padding:1px 8px;border-radius:99px;border:1px solid var(--line);white-space:nowrap}
.tag.ok{background:var(--add-bg);color:var(--add);border-color:transparent}
.tag.cl{background:var(--warn-bg);color:var(--warn);border-color:transparent}
.map{display:flex;gap:8px;flex-wrap:wrap;align-items:center;font-size:13px}
.node{padding:6px 12px;border-radius:6px;border:1.5px solid var(--line);background:var(--code)}
.node.new{border-color:var(--add);background:var(--add-bg);color:var(--add)}
.node.mod{border-color:var(--warn);background:var(--warn-bg);color:var(--warn)}
.node.aff{border-style:dashed;color:var(--muted)}
.legend{font-size:12px;color:var(--muted);margin-top:8px}
.stepper .ctl{display:flex;align-items:center;gap:8px;margin-bottom:12px;flex-wrap:wrap}
button{font:inherit;font-size:14px;padding:6px 14px;border-radius:6px;border:1px solid var(--line);background:var(--surface);color:var(--ink);cursor:pointer}
button:hover{border-color:var(--accent)}
button:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
button.on{background:var(--accent);color:#fff;border-color:var(--accent)}
button:disabled{opacity:.4;cursor:default}
.state{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media(max-width:600px){.state{grid-template-columns:1fr}}
pre{margin:0;background:var(--code);border-radius:6px;padding:10px 12px;font:13px/1.55 ui-monospace,Menlo,Consolas,monospace;overflow-x:auto;white-space:pre}
.lbl{font-size:12px;color:var(--muted);margin-bottom:4px}
.note{margin:10px 0 0}
.hl{background:var(--warn-bg);display:inline-block;width:100%}
.card{border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:6px;padding:12px;margin-bottom:10px}
.card.done{border-left-color:var(--add)}
.card.no{border-left-color:var(--del)}
.card p{margin:0 0 8px}
.row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.opt{display:block;width:100%;text-align:left;margin-bottom:8px}
.opt.right{background:var(--add-bg);border-color:var(--add);color:var(--add)}
.opt.wrong{background:var(--del-bg);border-color:var(--del);color:var(--del)}
.feedback{margin-top:6px;font-size:14px}
ul.chk{list-style:none;padding:0;margin:0}
ul.chk li{padding:6px 0;border-bottom:1px solid var(--line)}
ul.chk label{display:flex;gap:10px;cursor:pointer}
code{background:var(--code);padding:1px 5px;border-radius:4px;font-size:13px}
</style>
</head>
<body>
<main>
<h1>订单支付：失败后自动重试</h1>
<p class="sub">agent 刚完成的改动。先看行为变了什么，再决定要不要往下看。</p>
<div class="meter" id="meter"></div>

<section>
  <h2>这次改动在项目里的位置</h2>
  <div class="map">
    <span class="node aff">CartService</span>→<span class="node mod">OrderService</span>→<span class="node mod">PaymentClient</span>→<span class="node new">RetryQueue</span>→<span class="node aff">Notifier</span>
  </div>
  <div class="legend">绿色实线：新增　黄色实线：修改　灰色虚线：受影响但未改</div>
</section>

<section>
  <h2>行为变化（之前 → 现在）</h2>
  <div class="scroll">
  <table>
    <tr><th>场景</th><th>之前</th><th>现在</th><th>可信度</th></tr>
    <tr><td>支付成功</td><td class="s" colspan="2">订单 pending → paid，无变化</td><td><span class="tag ok">已实测</span></td></tr>
    <tr><td>支付超时</td><td class="b">抛错，订单丢失</td><td class="a">自动重试 3 次，订单保持 pending</td><td><span class="tag ok">已实测</span></td></tr>
    <tr><td>重试 3 次仍失败</td><td class="b">无此流程</td><td class="a">订单标记 failed，通知用户</td><td><span class="tag cl">agent 声称</span></td></tr>
    <tr><td>同一库存并发下单</td><td class="b">可能超卖</td><td class="b">可能超卖（未改动）</td><td><span class="tag cl">agent 声称</span></td></tr>
  </table>
  </div>
  <p class="note sub">“已实测”表示工具在改动前后各跑了一遍并记录了真实输出；“agent 声称”表示没人验证过，需要你亲自试。</p>
</section>

<section class="stepper">
  <h2>用一个具体订单走一遍</h2>
  <div class="ctl" id="scn">
    <button data-s="0" class="on">支付超时</button>
    <button data-s="1">重试后仍失败</button>
  </div>
  <div class="ctl">
    <button id="prev">上一步</button>
    <button id="next">下一步</button>
    <span id="pos" class="sub" style="margin:0"></span>
  </div>
  <div id="what" style="font-weight:600;margin-bottom:8px"></div>
  <div class="state">
    <div><div class="lbl">此刻的数据</div><pre id="data"></pre></div>
    <div><div class="lbl">对应代码</div><pre id="code"></pre></div>
  </div>
  <p class="note sub" id="why"></p>
</section>

<section>
  <h2>agent 替你做的选择</h2>
  <div id="assume"></div>
</section>

<section>
  <h2>先猜一下</h2>
  <p>如果 3 次重试都超时，用户的库存会怎样？</p>
  <div id="quiz"></div>
  <div class="feedback" id="qfb"></div>
</section>

<section>
  <h2>自己验证（还差 2 项）</h2>
  <ul class="chk" id="chk"></ul>
</section>
</main>

<script>
var scenes=[
 [
  {w:"用户提交订单",d:'{ sku: "A1", qty: 2 }\n库存: 5',c:"cart.checkout(items)",y:"入口没变，库存检查通过。"},
  {w:"创建订单，状态 pending",d:'order #42\nstatus: "pending"\nstock: 5 → 3',c:"order.create(items)\n// 先扣库存，再收款",y:"库存在这一步就扣了，后面失败要还回去。"},
  {w:"调用支付网关，超时",d:'order #42\nstatus: "pending"\npay: TIMEOUT (8s)',c:"await pay.charge(order)\n// throws TimeoutError",y:"以前这里直接抛错，订单和扣掉的库存都悬空。"},
  {w:"进入重试队列，等待 2 秒后第 1 次重试",d:'order #42\nstatus: "pending"\nretry: 1/3, next: +2s',c:"retryQueue.add(order, {\n  max: 3, backoff: 2000\n})",y:"这是本次新增的核心逻辑：失败不再终止，而是排队。"}
 ],
 [
  {w:"第 3 次重试仍超时",d:'order #42\nstatus: "pending"\nretry: 3/3 失败',c:"if (job.attempts >= max)\n  return onExhausted(order)",y:"重试用完，进入收尾分支。"},
  {w:"订单标记 failed，通知用户",d:'order #42\nstatus: "failed"\nstock: 3（未归还）',c:"order.markFailed()\nnotifier.send(user, 'pay_failed')",y:"注意库存仍是 3：失败后没有归还。这是下面的风险 #2。"}
 ]
];
var sc=0,st=0;
function render(){
  var s=scenes[sc][st];
  document.getElementById('what').textContent=s.w;
  document.getElementById('data').textContent=s.d;
  document.getElementById('code').textContent=s.c;
  document.getElementById('why').textContent=s.y;
  document.getElementById('pos').textContent=(st+1)+" / "+scenes[sc].length;
  document.getElementById('prev').disabled=st===0;
  document.getElementById('next').disabled=st===scenes[sc].length-1;
}
document.getElementById('prev').onclick=function(){if(st>0){st--;render()}};
document.getElementById('next').onclick=function(){if(st<scenes[sc].length-1){st++;render()}};
document.querySelectorAll('#scn button').forEach(function(b){b.onclick=function(){
  sc=+b.dataset.s;st=0;
  document.querySelectorAll('#scn button').forEach(function(x){x.classList.toggle('on',x===b)});
  render();
}});
render();

var assumptions=[
 {t:"库存检查和扣减不是原子操作。",r:"高并发下可能超卖。",ref:"order.create() 第 18 行",s:0},
 {t:"支付最终失败后不归还库存。",r:"失败订单会一直占用库存。",ref:"order.markFailed() 第 52 行",s:0},
 {t:"重试间隔固定为 2 秒，不做指数退避。",r:"网关故障时可能加重压力。",ref:"retryQueue.add() 第 9 行",s:0}
];
var done=0;
function renderAssume(){
  var box=document.getElementById('assume');box.innerHTML='';
  assumptions.forEach(function(a,i){
    var d=document.createElement('div');
    d.className='card'+(a.s===1?' done':a.s===2?' no':'');
    d.innerHTML='<p><b>风险 #'+(i+1)+'：</b>'+a.t+a.r+' <code>'+a.ref+'</code></p>';
    var row=document.createElement('div');row.className='row';
    if(a.s===0){
      [['接受',1],['需要修改',2]].forEach(function(p){
        var b=document.createElement('button');b.textContent=p[0];
        b.onclick=function(){a.s=p[1];renderAssume();meter()};row.appendChild(b);
      });
    }else{
      row.innerHTML='<span class="tag '+(a.s===1?'ok':'cl')+'">'+(a.s===1?'已接受，写入决策日志':'已标记，待修改')+'</span>';
    }
    d.appendChild(row);box.appendChild(d);
  });
}
var checks=[
 {t:"在本地模拟网关超时，确认订单停在 pending",v:true},
 {t:"让网关连续 3 次超时，确认订单变 failed",v:false},
 {t:"失败后查看库存是否被归还",v:false}
];
function renderChk(){
  var ul=document.getElementById('chk');ul.innerHTML='';
  checks.forEach(function(c){
    var li=document.createElement('li');
    var l=document.createElement('label');
    var cb=document.createElement('input');cb.type='checkbox';cb.checked=c.v;
    cb.onchange=function(){c.v=cb.checked;meter()};
    l.appendChild(cb);l.appendChild(document.createTextNode(c.t));
    li.appendChild(l);ul.appendChild(li);
  });
}
var quizDone=false;
function meter(){
  var pend=assumptions.filter(function(a){return a.s===0}).length;
  var v=checks.filter(function(c){return c.v}).length;
  document.getElementById('meter').innerHTML=
   '<span>行为实测 <b>2/4</b></span><span>风险已处理 <b>'+(3-pend)+'/3</b></span><span>手动验证 <b>'+v+'/3</b></span><span>预测题 <b>'+(quizDone?'已答':'未答')+'</b></span>';
}
var opts=[
 ["库存已归还，回到 5",false,"不对。代码里没有归还逻辑，这正是风险 #2。"],
 ["库存仍被占用，保持 3",true,"答对了。订单是 failed，库存却没还回去。"],
 ["不确定",false,"没关系，到上面第二个场景的最后一步看看数据。"]
];
var q=document.getElementById('quiz');
opts.forEach(function(o){
  var b=document.createElement('button');b.className='opt';b.textContent=o[0];
  b.onclick=function(){
    quizDone=true;
    q.querySelectorAll('button').forEach(function(x){x.disabled=true});
    b.classList.add(o[1]?'right':'wrong');
    document.getElementById('qfb').textContent=o[2]+(o[1]?'':' 这块会记入你的“待理解”列表。');
    meter();
  };
  q.appendChild(b);
});
renderAssume();renderChk();meter();
</script>
</body>
</html>

````
