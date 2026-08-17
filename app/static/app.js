async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: {"Content-Type":"application/json", ...(options.headers || {})},
    ...options,
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.detail || "Request failed");
  return data;
}
const pretty = value => JSON.stringify(value,null,2);

async function loadOverview(){
  const [overview,health,workflows] = await Promise.all([
    api("/api/overview"), api("/api/health"), api("/api/workflows")
  ]);
  document.getElementById("systemStatus").innerHTML = '<span class="dot"></span>Lab healthy';
  document.getElementById("providerMetric").textContent = health.provider;
  document.getElementById("departmentMetric").textContent = overview.departments.length;
  document.getElementById("workflowMetric").textContent = workflows.length;
  document.getElementById("departmentGrid").innerHTML = overview.departments.map((d,i)=>`
    <article><span>${String(i+1).padStart(2,"0")}</span><strong>${d}</strong>
    <p>Identify where deterministic automation, AI or RAG can add measurable value.</p></article>`).join("");
}
async function loadPrompts(){
  const items = await api("/api/prompts");
  document.getElementById("promptGrid").innerHTML = items.map(p=>`
    <article><strong>${p.name}</strong><p>${p.department} · ${p.description}</p></article>`).join("");
}
async function askKnowledge(){
  const result = document.getElementById("knowledgeResult");
  result.textContent = "Running retrieval + model workflow...";
  try{
    const data = await api("/api/knowledge/ask",{
      method:"POST",
      body:JSON.stringify({question:document.getElementById("knowledgeQuestion").value})
    });
    document.getElementById("knowledgeProvider").textContent = `${data.provider} · ${data.model}`;
    result.textContent = data.answer;
    document.getElementById("sources").innerHTML = data.sources.map(s=>`
      <div class="source"><strong>${s.title} · score ${s.score}</strong><p>${s.snippet}</p></div>`).join("");
    loadAudit();
  }catch(e){result.textContent=e.message}
}
async function runFinance(){
  const result = document.getElementById("workflowResult");
  result.textContent = "Running deterministic checks...";
  try{
    const data = await api("/api/workflows/run",{
      method:"POST",
      body:JSON.stringify({
        workflow_id:"finance-invoice-review",
        input:{
          supplier:document.getElementById("supplier").value,
          invoice_total:Number(document.getElementById("invoiceTotal").value),
          purchase_order_total:Number(document.getElementById("poTotal").value)
        }
      })
    });
    result.textContent = pretty(data);
    loadAudit();
  }catch(e){result.textContent=e.message}
}
async function loadAudit(){
  const items = await api("/api/audit");
  document.getElementById("auditList").innerHTML = items.length ? items.map(e=>`
    <div class="audit-event"><time>${e.timestamp}</time><span>${e.type}</span><strong>${e.message}</strong></div>`).join("")
    : '<div class="empty">No events yet.</div>';
}
document.querySelectorAll("[data-scroll]").forEach(btn=>btn.addEventListener("click",()=>document.getElementById(btn.dataset.scroll)?.scrollIntoView({behavior:"smooth"})));
document.getElementById("askKnowledge").addEventListener("click",askKnowledge);
document.getElementById("runFinanceWorkflow").addEventListener("click",runFinance);
Promise.all([loadOverview(),loadPrompts(),loadAudit()]).catch(e=>{
  document.getElementById("systemStatus").textContent = `Error: ${e.message}`;
});
