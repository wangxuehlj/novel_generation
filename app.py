import os
import io
import re
import requests
import json
from flask import (
    Flask, render_template_string, request,
    send_file,send_from_directory
)

# ------------ 智谱 GLM 配置 ------------
API_KEY = "c6aaed756bf34fd99d2be3aa0032d188.cVuMM83L4rdXEBqp"
API_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"

# ------------ Flask 实例 ------------
app = Flask(__name__)
app.secret_key = "xiaodan"

# ------------ 调用 GLM 通用函数 ------------
def call_glm(novel_text: str, prompt: str) -> str:
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "glm-4",
        "messages": [
            {"role": "system", "content": "你有着海量阅读各种类型小说的经验，非常精通编剧思维，有极强的分镜能力，同时你阅读过非常大量爆款的抖音短剧作品、漫剧作品，深谙抖音用户的心理，能够精准的把握抖音流量，知道该作品为什么爆，能准确分析出每一集短剧的爆点、爽点以及爆款结构、爆款题材等。"},
            {"role": "user", "content": prompt + novel_text}
        ],
        "temperature": 0.7,
        "max_tokens": 1500
    }
    resp = requests.post(API_URL, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"].strip()

# ------------ 前端模板（单页） ------------
HTML = """
<!doctype html>
<title>小说解析工作台</title>
<meta charset="utf-8">
<style>
body{margin:0;font-family:Arial;background:#f7f7f7}
header{background:#fff;border-bottom:1px solid #ddd;padding:12px 24px;font-size:18px;font-weight:bold;display:flex;align-items:center}
nav{display:flex;gap:12px}
nav button{padding:6px 16px;border:1px solid #ccc;background:#fff;cursor:pointer}
nav button.active{background:#007bff;color:#fff}
#btn-dl{margin-left:auto}
.container{display:flex;height:calc(100vh - 60px)}
aside{width:240px;background:#fff;border-right:1px solid #ddd;padding:16px}
main{flex:1;padding:24px;background:#fafafa;overflow-y:auto}
.section{display:none}
.section.active{display:block}
#status{font-size:12px;color:#666;margin-top:8px}
</style>

<header>
  小说解析工作台
  <nav>
    <button class="tab-btn active" data-sec="outline">大纲</button>
    <button class="tab-btn" data-sec="chars">人物</button>
    <button class="tab-btn" data-sec="relations">人物关系</button>
  </nav>
  <button id="btn-dl">下载解析结果</button>
</header>

<div class="container">
  <aside>
    <input type=file id="file-input" accept=".txt" required>
    <button id="upload-btn">上传并解析</button>
    <p id="status">等待上传</p>
  </aside>

  <main>
   <section id="outline" class="section active">
  <h2>大纲</h2>
  <div id="outline-content">（等待上传）</div>

  <!-- 新增：生成完成后直接可下载 -->
  <div style="margin-top:12px">
    <button id="btn-dl-novel" disabled>下载生成小说</button>
  </div>
</section>

    <section id="chars" class="section">
      <h2>人物</h2>
      <div id="chars-content">（等待上传）</div>
    </section>

    <section id="relations" class="section">
      <h2>人物关系</h2>
      <div id="relations-content">（等待上传）</div>
    </section>
  </main>
</div>

<script>
/* ----------  tab 切换  ---------- */
document.querySelectorAll('.tab-btn').forEach(btn=>{
  btn.onclick=()=>{
    document.querySelectorAll('.tab-btn').forEach(b=>b.classList.remove('active'));
    document.querySelectorAll('.section').forEach(s=>s.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(btn.dataset.sec).classList.add('active');
  };
});

/* ----------  上传 + 解析  ---------- */
document.getElementById('upload-btn').onclick = async ()=>{
  const file = document.getElementById('file-input').files[0];
  if (!file) { alert('请选择文件'); return; }
  document.getElementById('status').textContent = '解析中...';

  const novelText = await file.text();
  try {
    const res = await fetch('/api/analyze', {
      method: 'POST',
      body: novelText,
      headers: {'Content-Type': 'text/plain; charset=utf-8'}
    });
    if (!res.ok) throw new Error(await res.text());
    const data = await res.json();
    

    // 填充
    document.getElementById('outline-content').innerText   = data.outline;
    document.getElementById('chars-content').innerHTML     = data.chars.map(c=>`
      <div style="margin:8px 0"><b>${c.name}</b> · ${c.identity}<br/><small>${c.brief}</small></div>`).join('');
    document.getElementById('relations-content').innerHTML = data.relations.map(r=>`
      <div style="margin:6px 0">${r.from} → ${r.to} ：${r.relation}</div>`).join('');
// 启用下载按钮并一次性绑定下载链接
const btnDl = document.getElementById('btn-dl-novel');
btnDl.disabled = false;
btnDl.onclick = () => {
  const blob = new Blob([data.novel], {type: 'text/plain; charset=utf-8'});
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = 'generated_novel.txt'; a.click();
  URL.revokeObjectURL(url);
};
    document.getElementById('status').textContent = '解析完成';
  } catch (err) {
    document.getElementById('status').textContent = '出错：' + err;
  }
};

/* ----------  下载  ---------- */
document.getElementById('btn-dl').onclick = () => {
  if (!document.getElementById('outline-content').innerText.trim()) {
    alert('请先上传并解析小说'); return;
  }
  location.href = '/download_report';
};
</script>
"""

# ------------ 路由 ------------
@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/api/analyze", methods=["POST"])
def api_analyze():
    novel = request.get_data(as_text=True)

    outline   = call_glm(novel, "你是一位资深中文小说编辑，请根据以下原文梳理出这篇小说的类型流派、叙事风格、故事梗概，并分析出人物小传、人物世界观、人物关系、故事大纲")
    chars_txt = call_glm(novel, "从以下小说中提炼全部主要人物，返回 JSON 数组，字段：name（人名）、identity（身份/标签）。")
    rels_txt  = call_glm(novel, "从以下小说中提炼人物关系，返回 JSON 数组，字段：from（人名）、to（人名）、relation（关系描述）。")

    def strip(text): return re.sub(r"```json|```", "", text).strip()

    try:    chars = json.loads(strip(chars_txt))
    except: chars = []
    try:    relations = json.loads(strip(rels_txt))
    except: relations = []
    # 在 api/analyze 尾部 return 之前加两行
    generated_novel = call_glm(outline, "仿写出同类文章，具有相似的爽点、爆点的小说，注意小说要分章，每章前面加「第X章：」")  # 已生成
    app.config["_last_novel"] = generated_novel  # 缓存
    return {
        "outline": outline,
        "chars": chars,
        "relations": relations,
        "novel": generated_novel  # 前端不显示，但下载按钮会用到
    }
    # app.config["_last_analyze"] = {"outline": outline, "chars": chars, "relations": relations}
    # return app.config["_last_analyze"]

@app.route("/download_report")
def download_report():
    data = app.config.get("_last_analyze", {})
    if not data: return "暂无解析结果，请先上传小说", 404

    outline, chars, relations = data["outline"], data["chars"], data["relations"]
    lines = ["========== 大  纲 ==========", outline,
             "\n========== 人  物 =========="]
    for c in chars: lines.append(f"· {c['name']}  ({c['identity']})  {c['brief']}")
    lines.append("\n========== 人物关系 ==========")
    for r in relations: lines.append(f"· {r['from']}  →  {r['to']}  ：{r['relation']}")

    byte_io = io.BytesIO("\n".join(lines).encode("utf-8"))
    byte_io.seek(0)
    return send_file(byte_io, as_attachment=True, download_name="novel_report.txt",
                     mimetype="text/plain; charset=utf-8")

@app.route('/favicon.ico')
def favicon():
    return send_from_directory(os.path.join(app.root_path), 'favicon.ico', mimetype='image/vnd.microsoft.icon')
if __name__ == "__main__":
    app.run(debug=True)