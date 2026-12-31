"use strict"; // 开启严格模式
const hostedDemo = /\/static\/(?:index\.html)?$/.test(location.pathname);
let token = hostedDemo ? "" : sessionStorage.getItem("hotel-token") || ""; // 会话只保存在当前浏览器标签会话
let user = null, page = hostedDemo && location.hash === "#handoff" ? "tasks" : "rooms", demoData = null; // 当前用户和页面状态
const projectDocs = "https://github.com/gq001-X/personalwebGQ";
const $ = (id) => document.getElementById(id); // 按唯一标识取得元素
const names = {DONE:"已清扫",PENDING:"待完成",PASSED:"已通过",UNKNOWN:"记录缺失",NOT_APPLICABLE:"无需复查",ASSIGNED:"待接手",ACCEPTED:"已接手",DRAFT:"待审核",PUBLISHED:"已发布",guest:"访客",admin:"管理员",front:"前台",house:"客房"}; // 业务状态中文映射
const pages = {rooms:["房态总览","查看清扫、查房与维修复查状态，核对后再交接。"],tasks:["交接任务","指定人员确认接手，才算完成交接。"],knowledge:["知识库问答","先检索本店资料，再由本地模型给出带来源的说明。"],wiki:["知识 Wiki","将规则整理成知识页面，经管理员审核后发布。"],graph:["知识图谱","查看业务单与规则、Wiki之间的关系及其依据。"],admin:["管理与审计","管理本店账号、维护版本化资料，查看操作记录。"]}; // 页面说明
const guestTitle = key => ({tasks:"交接演练", knowledge:"规则原文", wiki:"知识维护"}[key] || pages[key][0]);
const publicDescriptions = {
    rooms: "点选房间查看合成样例和核对依据。模型问答和交接写入需登录本机工作台。",
    tasks: "这里用合成样例演练，切换房间会重置进度。模型问答和交接写入需登录本机工作台。",
    knowledge: "查看房态规则、来源和版本。",
    wiki: "查看知识页从规则整理到人工审核的流程。",
    graph: "查看房态样例与规则之间的关联。"
};
/** 入参为标签、文字及样式；返回安全DOM节点，创建失败抛出异常。 */ // 通用节点工具说明
function el(tag,text="",cls=""){const node=document.createElement(tag);node.textContent=text;if(cls)node.className=cls;return node;} // 使用textContent防止资料脚本注入
/** 入参为父节点与子节点；返回父节点，无效节点抛出异常。 */ // 布局工具说明
function put(parent,...children){parent.append(...children);return parent;} // 避免拼接用户HTML
/** 入参为按钮文字、操作和样式；返回按钮，失败交由run显示。 */ // 操作按钮说明
function button(text,action,cls="secondary"){const b=el("button",text,cls);b.type="button";b.onclick=()=>run(b,action);return b;} // 所有异步操作显示忙碌状态
/** 入参为控件与异步操作；无返回值，异常显示中文提示。 */ // 操作包装说明
async function run(control,action){control.disabled=true;try{await action();}catch(e){notify(e.message);}finally{control.disabled=false;}} // 防止双击重复请求
/** 入参为提示文字；无返回值，节点缺失时抛出异常。 */ // 通知工具说明
function notify(message){$("toast").textContent=message;$("toast").style.display="block";setTimeout(()=>{$("toast").style.display="none";},5000);} // 不展示堆栈
/** 入参为路径、方法与请求体；返回data，接口失败抛出中文异常。 */ // API访问说明
async function api(path,method="GET",body){if(user?.role==="guest"&&path!=="/api/login"&&path!=="/api/demo"){const key=path.split("/").pop();if(method==="GET"&&Object.hasOwn(demoData,key))return demoData[key];throw new Error("请先登录后使用此功能");}if(hostedDemo)throw new Error("当前是只读演示");const headers={};if(token)headers.Authorization="Bearer "+token;if(body!==undefined)headers["Content-Type"]="application/json";const response=await fetch(path,{method,headers,body:body===undefined?undefined:JSON.stringify(body)});const result=await response.json();if(!result.ok){if(response.status===401&&path!=="/api/login")signout();throw new Error(result.error.msg);}return result.data;} // 服务端始终决定权限
/** 入参为秒级时间；返回本地格式字符串，无时间返回待确认。 */ // 时间显示说明
function date(value){return value?new Date(value*1000).toLocaleString("zh-CN",{hour12:false}):"待确认";} // 不将空时间显示为已确认
/** 无入参；无返回值，清理浏览器会话。 */ // 退出说明
function signout(){token="";user=null;sessionStorage.removeItem("hotel-token");$("workspace").hidden=true;$("login-view").hidden=false;if($("detail-dialog").open)$("detail-dialog").close();} // 前端状态与用户身份一起清空
/** 无入参；加载身份与页面，失败抛出供外层处理。 */ // 启动工作台说明
async function boot(){if(!token){await bootDemo();return;}user=await api("/api/me");$("login-view").hidden=true;$("workspace").hidden=false;$("hotel-name").textContent=user.hotel;$("logout").textContent="退出";$("identity").textContent=user.name+" · "+names[user.role];$("plan-badge").textContent=(user.plan==="teaching"?"教学版":"基础版")+" · "+user.used+"/"+user.quota;const nav=$("navigation");nav.replaceChildren();for(const key of Object.keys(pages)){if(key==="admin"&&user.role!=="admin")continue;const b=button(pages[key][0],()=>show(key),key===page?"active":"");b.dataset.page=key;nav.append(b);}if(page==="admin"&&user.role!=="admin")page="rooms";await show(page);} // 真实角色控制菜单但不替代后端鉴权
/** 入参为页面标识；无返回值，接口异常继续抛出。 */ // 页面切换说明
async function show(key){
    page=key;
    const guest = user.role === "guest";
    if (hostedDemo) history.replaceState(null, "", location.pathname + location.search + (key === "tasks" ? "#handoff" : ""));
    $("page-title").textContent = guest ? guestTitle(key) : pages[key][0];
    $("page-description").textContent = guest ? publicDescriptions[key] : pages[key][1];
    document.querySelectorAll("nav button").forEach(b=>b.classList.toggle("active",b.dataset.page===key));const root=$("page-content");root.replaceChildren(el("p","正在读取本店数据…","muted"));const renders={rooms:renderRooms,tasks:renderTasks,knowledge:renderKnowledge,wiki:renderWiki,graph:renderGraph,admin:renderAdmin};const content=el("div");await renders[key](content);if(page===key)root.replaceChildren(...content.childNodes);} // 每次重新从接口获取数据
/** 入参为标题及内部节点；返回内容面板，DOM错误抛出。 */ // 面板工具说明
function panel(title,...nodes){return put(el("section","","panel"),el("h2",title),...nodes);} // 保持页面语义结构
/** 入参为标识、标签、输入类型；返回字段对象，DOM错误抛出。 */ // 表单字段说明
function field(id,label,type="text"){const box=el("label",label);const input=el(type==="textarea"?"textarea":"input");input.id=id;if(type!=="textarea")input.type=type;box.append(input);return {box,input};} // 表单有可读标签
/** 入参为证据数组；返回来源区域，字段缺失时显示空串。 */ // 引用展示说明
function sources(items){const box=el("div");for(const item of items){const d=el("details","","evidence");put(d,el("summary",item.title+" · v"+item.version),el("p",item.body),el("small",item.source+" · "+item.id));box.append(d);}return box;} // 原始资料一律纯文本渲染
/** 入参为回答对象；返回模型状态与解释区域，DOM错误抛出。 */ // 回答展示说明
function answerView(answer, receipt) {
    const modelUsed = answer.mode === "ollama";
    const view = put(el("div"),
        el("span", modelUsed ? "本地模型已回答" : "规则模式 · 本次未使用模型", modelUsed ? "badge good" : "badge warn"),
        el("p", answer.explanation, "answer-text"),
        el("p", "引用：" + (answer.citations.join("、") || "没有找到依据"), "hint"));
    if (receipt) {
        const mode = modelUsed ? "Ollama · " + answer.model : "规则模式";
        view.append(el("p", "调用记录 · " + date(receipt.created) + " · " + receipt.action + " · " + mode + " · 编号 " + receipt.id, "hint"));
    }
    return view;
}
/** 入参为页面容器；绘制真实房态，接口失败抛出。 */ // 房态页说明
async function renderRooms(root){const items=await api("/api/cases");root.replaceChildren();const stats=el("div","","stats");for(const [label,value,desc] of [["演示房间",items.length,"仅当前酒店数据"],["需要核实",items.filter(x=>x.reasons.length).length,"来自确定性规则"],["记录齐全",items.filter(x=>!x.reasons.length).length,"仍需人工决定交付"]]){stats.append(put(el("div","","stat"),el("span",label),el("strong",String(value)),el("span",desc)));}root.append(stats);
    if (user.role === "guest") {
        root.append(put(el("section", "", "practice-entry"),
            el("p", "试一试前台分派、指定人员接手和房态变化，再下载本次操作记录。"),
            button("开始交接演练", () => openPractice(null), "primary")));
    }
    const grid=el("div","","rooms");for(const item of items){const card=el("article","","room-card");put(card,put(el("div","","room-top"),el("span",item.room+" 房","room-number"),el("span",item.reasons.length?"待核实":"记录齐全",item.reasons.length?"badge warn":"badge good")));for(const [label,value] of [["清扫",item.cleaning],["查房",item.inspection],["维修复查",item.repair]])card.append(put(el("div","","state-row"),el("span",label),el("strong",names[value])));put(card,el("p",item.note,"hint"),el("p",(hostedDemo ? "样例时间 " : "快照 ")+date(item.updated)+" · v"+item.version,"hint"));const actions=el("div","","room-actions");actions.append(button(hostedDemo ? "查看核对依据" : "核对与交接",()=>inspect(item),"primary"));if(user.role==="admin")actions.append(button("编辑演示",()=>editCase(item)));card.append(actions);grid.append(card);}root.append(grid);} // 不把可售当作查房完成
/** 入参为房态记录；显示Harness结果，接口失败抛出。 */ // 房态核对说明
async function inspect(item){if(user.role==="guest"){inspectDemo(item);return;}$("dialog-title").textContent=item.room+"房 · 房态核对";const body=$("dialog-body");body.replaceChildren(el("p","正在核对版本、检索依据并调用本地模型…","muted"));$("detail-dialog").showModal();try{const result=await api("/api/checks","POST",{case_id:item.id,expected_version:item.version});body.replaceChildren(el("span",result.reasons.length?"需要人工核实":"记录齐全，仍需人工确认",result.reasons.length?"badge warn":"badge good"));if(result.reasons.length)body.append(el("p",result.reasons.join("；")));const trace=el("div","","trace");result.trace.forEach(t=>trace.append(el("span",t)));put(body,trace,answerView(result.answer),sources(result.evidence),el("p",result.notice+" · "+(result.elapsed_ms/1000).toFixed(1)+"秒","hint"));body.append(panel("本次交接清单", ...result.handoff.tasks.map(task=>el("p",task))));
    if(user.role!=="house"){const people=await api("/api/receivers");const label=el("label","交接给客房人员");const select=el("select");select.id="receiver";for(const person of people){const option=el("option",person.name+"（"+person.id+"）");option.value=person.id;select.append(option);}label.append(select);const note=field("handoff-note","人工补充事项","textarea");const confirmed=el("input");confirmed.type="checkbox";confirmed.id="handoff-confirm";const checkLabel=put(el("label","","check-label"),confirmed,el("span","我已阅读依据，确认将待办交给指定人员"));put(body,label,note.box,checkLabel,button("确认并创建交接",async()=>{await api("/api/handoffs","POST",{run_id:result.id,receiver:select.value,note:note.input.value,confirmed:confirmed.checked});$("detail-dialog").close();notify("交接已创建，等待对方确认接手");await show("tasks");},"primary"));}}catch(e){body.replaceChildren(el("p",e.message,"error"));}} // 人工按钮才触发本地写操作
/** 入参为房态；显示合成记录编辑，错误由run处理。 */ // 演示管理说明
function editCase(item){$("dialog-title").textContent="编辑演示快照 · "+item.room+"房";const body=$("dialog-body");body.replaceChildren(el("p","仅修改本地合成数据，不连接真实酒店系统。","hint"));const values={inspection:["PENDING","PASSED","UNKNOWN"],repair:["PENDING","PASSED","UNKNOWN","NOT_APPLICABLE"]};const selects={};for(const key of Object.keys(values)){const label=el("label",key==="inspection"?"查房状态":"维修复查");const select=el("select");for(const value of values[key]){const option=el("option",names[value]);option.value=value;option.selected=value===item[key];select.append(option);}selects[key]=select;label.append(select);body.append(label);}body.append(button("保存新版本",async()=>{await api("/api/admin/cases/"+item.id,"PATCH",{expected_version:item.version,inspection:selects.inspection.value,repair:selects.repair.value});$("detail-dialog").close();await show("rooms");notify("演示快照已更新，旧核对结果需重新生成");},"primary"));$("detail-dialog").showModal();} // 版本冲突由服务端拦截
let practiceRoom = null;
async function openPractice(room) {
    if ($("detail-dialog").open) $("detail-dialog").close();
    practiceRoom = room;
    await show("tasks");
    if (window.scrollY > 0) window.scrollTo(0, 0);
}

async function renderTasks(root) {
    if (user.role === "guest") {
        hotelPractice.mount(root, demoData, practiceRoom);
        practiceRoom = null;
        return;
    }
    const items = await api("/api/handoffs");
    root.replaceChildren();
    if (!items.length) {
        root.append(el("p","暂无交接任务。先在房态总览中完成核对并创建交接。","empty"));
        return;
    }
    for (const task of items) {
        const card = panel(task.case_id + " · " + names[task.status],
            el("p", "接手人 " + task.receiver_name + " · 分派于 " + date(task.created)),
            el("p", task.note || "请按核对结果确认待办。", "muted"),
            el("p", "确认时间 " + date(task.accepted), "hint"));
        if (task.plan) card.append(...task.plan.tasks.map(job => el("p", job)));
        if (task.receiver === user.id && task.status === "ASSIGNED") {
            card.append(button("确认接手", async () => {
                await api("/api/handoffs/" + task.id + "/accept", "POST");
                notify("已记录接手，房间交付仍需人工决定");
                await show("tasks");
            }, "primary"));
        }
        root.append(card);
    }
}

/** 入参为容器；展示知识库和问答，接口失败抛出。 */ // RAG页面说明
async function renderKnowledge(root){const docs=await api("/api/knowledge");if(hostedDemo){
        root.replaceChildren(panel("公开知识资料",
            el("p","展开资料查看原文、来源与版本。工作人员可在本地工作台登录后提问。","hint"),sources(docs)));
        return;
    }if(user.role==="guest"){root.replaceChildren(panel("公开知识资料",el("p","免登录可查看规则原文；登录后可体验真实AI问答。","hint"),button("登录体验 AI 问答",signout,"primary"),sources(docs)));return;}
    const q = field("rag-question", "想核对什么？", "textarea");
    q.input.placeholder = "例如：已清扫但未查房应该怎么办？";
    const result = el("div");
    q.input.addEventListener("input", () => result.replaceChildren());
    const ask = button("查找依据并回答", async () => {
        const question = q.input.value;
        result.replaceChildren(el("p", "正在查找依据…", "muted"));
        try {
            const data = await api("/api/ask", "POST", {question});
            if (question === q.input.value) {
                result.replaceChildren(answerView(data.answer, data.receipt), sources(data.evidence));
            }
        } catch (error) {
            if (question === q.input.value) result.replaceChildren(el("p", error.message, "error"));
        }
    }, "primary");
    root.replaceChildren(panel("根据本店资料提问", q.box, ask, result), panel("版本化资料 · " + docs.length + "篇", sources(docs)));
}
/** 入参为容器；显示模型维护的知识页面，接口失败抛出。 */ // Wiki页面说明
async function renderWiki(root){if(hostedDemo){root.replaceChildren(panel("知识维护流程",el("p","管理员选择版本化规则，由模型生成 Wiki 草稿，经人工审核后发布。")));return;}if(user.role==="guest"){root.replaceChildren(panel("模型整理与人工审核",el("p","管理员选择版本化规则，由本机Ollama生成Wiki草稿；审核发布后，酒店用户可查看。"),el("p","访客展示不读取酒店内部Wiki，也不会将规则示例冒充模型生成结果。","hint"),button("登录查看知识 Wiki",signout,"primary")));return;}const items=await api("/api/wiki");root.replaceChildren();if(user.role==="admin"){const docs=await api("/api/knowledge");const label=el("label","选择知识来源");const select=el("select");for(const doc of docs){const option=el("option",doc.title+" · v"+doc.version);option.value=doc.id;select.append(option);}label.append(select);root.append(panel("让本地模型整理知识页",el("p","生成后保存为待审核草稿；阅读并发布后，普通用户才能看到。","hint"),label,button("生成 Wiki 草稿",async()=>{await api("/api/wiki/compile","POST",{source_id:select.value});notify("模型已生成草稿，请审核后发布");await show("wiki");},"primary")));}if(!items.length)root.append(el("p","暂无知识页面。管理员可从已有资料生成并审核发布。","empty"));for(const item of items){const card=panel(item.title,el("span",names[item.status],"badge"),el("p",item.body,"answer-text"),el("p","来源 "+item.source_id+" · 使用v"+item.source_version+" / 当前v"+item.current_version+" · "+item.model,"hint"));if(item.source_version!==item.current_version)card.append(el("p","来源已有更新，请以原始规则为准。","error"));if(user.role==="admin"&&item.status==="DRAFT")card.append(button("审核并发布",async()=>{await api("/api/wiki/"+item.id+"/publish","POST");notify("知识页已发布");await show("wiki");},"primary"));root.append(card);}} // 明确区分模型草稿和人工发布
/** 入参为容器；绘制关系图，接口失败抛出。 */ // 图谱页面说明
async function renderGraph(root){const data=await api("/api/graph");root.replaceChildren();const ns="http://www.w3.org/2000/svg";const svg=document.createElementNS(ns,"svg");svg.setAttribute("class","graph");svg.setAttribute("viewBox","0 0 900 "+Math.max(430,Math.max(data.nodes.filter(n=>n.type==="case").length,data.nodes.filter(n=>n.type!=="case").length)*74+50));svg.setAttribute("role","img");svg.setAttribute("aria-label","业务单与规则的关系图");const positions={};let left=0,right=0;for(const node of data.nodes){positions[node.id]={x:node.type==="case"?140:670,y:50+((node.type==="case"?left++:right++)*74)};}for(const edge of data.edges){const s=positions[edge.subject],t=positions[edge.object];if(!s||!t)continue;const line=document.createElementNS(ns,"line");for(const [key,value] of Object.entries({x1:s.x+100,y1:s.y,x2:t.x-150,y2:t.y}))line.setAttribute(key,value);svg.append(line);}for(const node of data.nodes){const p=positions[node.id];const group=document.createElementNS(ns,"g");const rect=document.createElementNS(ns,"rect");for(const [key,value] of Object.entries({x:p.x-130,y:p.y-23,width:260,height:46,rx:8}))rect.setAttribute(key,value);if(node.type==="case")rect.setAttribute("class","case-node");const text=document.createElementNS(ns,"text");text.setAttribute("x",p.x);text.setAttribute("y",p.y+5);text.setAttribute("text-anchor","middle");text.textContent=node.label.length>18?node.label.slice(0,18)+"…":node.label;group.append(rect,text);svg.append(group);}root.append(panel("对象与关系 · "+data.nodes.length+"个节点 / "+data.edges.length+"条关联",put(el("div","","graph-container"),svg)));const list=el("div","","source-list");data.edges.forEach(e=>list.append(el("p",e.subject+" — "+e.predicate+" — "+e.object+"；依据："+e.evidence)));root.append(panel("关系证据",list));} // 图形来自可查询节点和边而非静态示意图
/** 入参为容器；展示租户内管理能力，接口失败抛出。 */ // 管理页面说明
async function renderAdmin(root){const [members,logs]=await Promise.all([api("/api/admin/users"),api("/api/admin/audits")]);root.replaceChildren();const table=el("table");const head=el("tr");["账号","姓名","角色","状态","操作"].forEach(t=>head.append(el("th",t)));table.append(head);for(const member of members){const row=el("tr");[member.username,member.name,names[member.role],member.active?"启用":"停用"].forEach(t=>row.append(el("td",t)));const cell=el("td");if(member.id!==user.id)cell.append(button(member.active?"停用":"启用",async()=>{await api("/api/admin/users/"+member.id,"PATCH",{active:!member.active});await show("admin");}));row.append(cell);table.append(row);}root.append(panel("本店账号",put(el("div","","table-wrap"),table)));const username=field("new-username","新账号（字母、数字、下划线）"),name=field("new-name","显示名"),password=field("new-password","密码（至少12位）","password");const roleLabel=el("label","角色"),role=el("select");for(const value of ["front","house","admin"]){const option=el("option",names[value]);option.value=value;role.append(option);}roleLabel.append(role);const create=panel("创建账号",username.box,name.box,password.box,roleLabel,button("创建本店用户",async()=>{await api("/api/admin/users","POST",{username:username.input.value,name:name.input.value,password:password.input.value,role:role.value});notify("用户已创建");await show("admin");},"primary"));const kid=field("knowledge-id","知识编号（字母或数字）"),title=field("knowledge-title","标题"),body=field("knowledge-body","规则正文","textarea"),source=field("knowledge-source","来源说明"),version=field("knowledge-version","当前版本（新建填0）","number");version.input.value="0";const editor=panel("维护知识资料",kid.box,title.box,body.box,source.box,version.box,button("保存新版本",async()=>{await api("/api/admin/knowledge/"+encodeURIComponent(kid.input.value),"PUT",{title:title.input.value,body:body.input.value,source:source.input.value,expected_version:Number(version.input.value)});notify("版本化资料已保存");await show("knowledge");},"primary"));root.append(put(el("div","","two-column"),create,editor));const auditList=el("div");for(const log of logs.slice(0,30))auditList.append(el("p",date(log.created)+" · "+log.user_id+" · "+log.action+" · "+log.target+(log.action==="rag_query"?" · 编号 "+log.id:""),"hint"));root.append(panel("最近操作审计",auditList.children.length?auditList:el("p","暂无记录","muted")));} // 管理动作不能跨越租户
$("login-form").addEventListener("submit",async(event)=>{event.preventDefault();const submit=event.currentTarget.querySelector("button");submit.disabled=true;$("login-error").textContent="";try{const data=await api("/api/login","POST",{username:$("username").value,password:$("password").value});token=data.token;sessionStorage.setItem("hotel-token",token);$("password").value="";await boot();}catch(e){$("login-error").textContent=e.message;}finally{submit.disabled=false;}}); // 登录失败不吞掉提示
$("logout").onclick=()=>run($("logout"),async()=>{if(hostedDemo){location.assign(projectDocs);return;}if(user?.role!=="guest")await api("/api/logout","POST");signout();}); // 服务端撤销后清理本地
$("refresh").onclick=()=>run($("refresh"),boot); // 刷新配额和当前页面
$("close-dialog").onclick=()=>$("detail-dialog").close(); // 用户可随时关闭详情

/** 无入参；打开免登录工作台；资料加载失败交由外层显示登录入口。 */ // 访客启动说明
async function loadHostedDemo() {
    const response = await fetch(new URL("public-demo.json", location.href));
    if (!response.ok) throw new Error("暂时无法加载公开样例，请刷新重试。");
    return response.json();
}

async function bootDemo(){demoData=hostedDemo ? await loadHostedDemo() : await api("/api/demo");user={role:"guest",id:"public-guest"};if(page==="admin")page="rooms";$("login-view").hidden=true;$("workspace").hidden=false;$("hotel-name").textContent="山海旅居 · 公开演示";$("plan-badge").textContent="免登录 · 合成样例";$("identity").textContent="访客浏览";$("logout").textContent=hostedDemo ? "项目与验收说明" : "工作人员登录";$("refresh").hidden=hostedDemo;const nav=$("navigation");nav.replaceChildren();for(const key of Object.keys(pages)){if(key==="admin")continue;const b=button(guestTitle(key),()=>show(key));b.dataset.page=key;nav.append(b);}await show(page);} // 不创建匿名酒店账号或放宽原业务鉴权
/** 入参为公开房态样本；显示规则依据；不调用模型且不创建交接记录。 */ // 访客核对说明
function inspectDemo(item){$("dialog-title").textContent=item.room+"房 · 公开样例核对";$("dialog-body").replaceChildren(el("span","规则演示 · 未调用模型","badge"),el("p",item.reasons.length?item.reasons.join("；"):"示例记录齐全，交付仍需人工决定。"),sources(demoData.knowledge),el("p",hostedDemo ? "本页展示固定合成样例和规则依据。" : "这里展示固定合成样例。实际AI解释、交接和管理操作需工作人员登录。","hint"));$("dialog-body").append(button("用本房演练交接",()=>openPractice(item.room),"primary"));
    if(!hostedDemo)$("dialog-body").append(button("登录体验完整功能",signout,"primary"));$("detail-dialog").showModal();} // 保留明确的人工和权限边界
$("guest-entry").onclick=()=>run($("guest-entry"),bootDemo); // 登录页可随时返回免登录演示

if (hostedDemo) {
    $("login-view").hidden = true;
    bootDemo().catch((error) => {
        $("workspace").hidden = false;
        $("page-title").textContent = "公开演示暂时无法加载";
        $("refresh").hidden = true;
        $("logout").textContent = "项目与验收说明";
        $("page-content").replaceChildren(panel("连接中断", el("p",error.message),
            button("重新加载", () => location.reload(), "primary")));
    });
} else {
    boot().catch(() => signout());
}
