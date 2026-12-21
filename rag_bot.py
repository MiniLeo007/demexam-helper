import os
import sys
import chromadb
import requests
from flask import Flask, request, jsonify, render_template_string

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:1.5b"
KB_DIR = "knowledge_base"
DB_DIR = "./chroma_db"

def load_knowledge_base():
    client = chromadb.PersistentClient(path=DB_DIR)
    collection = client.get_or_create_collection("demexam_knowledge")
    documents = []
    ids = []
    if not os.path.isdir(KB_DIR):
        raise FileNotFoundError(f"Папка {KB_DIR} не найдена")
    for filename in sorted(os.listdir(KB_DIR)):
        if filename.endswith(".txt"):
            filepath = os.path.join(KB_DIR, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                text = f.read().strip()
            if text:
                documents.append(text)
                ids.append(filename)
    if documents:
        collection.upsert(documents=documents, ids=ids)
    print(f"[OK] Загружено документов: {len(documents)}")
    return collection

def ask_ollama(question, context):
    prompt = f"""Ты — помощник студента на демэкзамене по специальности 09.02.13.
Отвечай на русском языке, опираясь на следующий контекст из билетов и методичек.
Если в контексте нет ответа — честно скажи "Не знаю".

КОНТЕКСТ:
{context}

ВОПРОС СТУДЕНТА: {question}

ОТВЕТ:"""
    resp = requests.post(
        OLLAMA_URL,
        json={"model": MODEL_NAME, "prompt": prompt, "stream": False},
        timeout=120
    )
    resp.raise_for_status()
    return resp.json().get("response", "")

app = Flask(__name__)
collection = load_knowledge_base()

HTML = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<title>ИИ-помощник демэкзамена</title>
<style>
    body { font-family: Arial, sans-serif; max-width: 900px; margin: 0 auto; padding: 20px; background: #f5f7fa; }
    h1 { color: #2c5364; }
    .chat { border: 1px solid #ccc; padding: 20px; height: 500px; overflow-y: auto; background: white; border-radius: 10px; }
    .msg { margin: 10px 0; padding: 12px; border-radius: 10px; white-space: pre-wrap; }
    .user { background: #e3f2fd; margin-left: 50px; }
    .bot { background: #f1f8e9; margin-right: 50px; }
    .sources { font-size: 0.85em; color: #666; margin-top: 8px; font-style: italic; }
    input { width: 70%; padding: 10px; border-radius: 5px; border: 1px solid #ccc; }
    button { padding: 10px 20px; background: #2c5364; color: white; border: none; border-radius: 5px; cursor: pointer; }
    button:hover { background: #203a43; }
</style>
</head>
<body>
    <h1>🤖 ИИ-помощник демэкзамена 09.02.13</h1>
    <p>Задай вопрос по билетам, методичке или демэкзамену</p>
    <div class="chat" id="chat"></div>
    <input type="text" id="msg" placeholder="Например: Что такое RAG?" onkeydown="if(event.key==='Enter') send()">
    <button onclick="send()">Отправить</button>
    <script>
        async function send() {
            const input = document.getElementById('msg');
            const chat = document.getElementById('chat');
            const text = input.value.trim();
            if (!text) return;
            chat.innerHTML += '<div class="msg user"><b>👨‍🎓 Студент:</b> ' + text + '</div>';
            input.value = '';
            try {
                const resp = await fetch('/ask', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({question: text})
                });
                const data = await resp.json();
                let sources = '';
                if (data.sources && data.sources.length > 0) {
                    sources = '<div class="sources">📚 Источники: ' + data.sources.join(', ') + '</div>';
                }
                chat.innerHTML += '<div class="msg bot"><b>🤖 ИИ:</b> ' + data.answer + sources + '</div>';
            } catch (e) {
                chat.innerHTML += '<div class="msg bot"><b>Ошибка:</b> ' + e + '</div>';
            }
            chat.scrollTop = chat.scrollHeight;
        }
    </script>
</body>
</html>"""

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/ask', methods=['POST'])
def ask():
    question = request.json.get('question', '')
    results = collection.query(query_texts=[question], n_results=2)
    context = "\n\n".join(results["documents"][0])
    sources = results["ids"][0]
    answer = ask_ollama(question, context)
    return jsonify({'answer': answer, 'sources': sources})

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8080)
