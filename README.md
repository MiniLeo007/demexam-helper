# 🤖 ИИ-помощник демэкзамена 09.02.13

Локальный RAG-помощник по билетам и методичке демонстрационного экзамена
по специальности **09.02.13 «Интеграция решений с применением технологий ИИ»**.

## Стек

- **Ollama** с моделью `qwen2.5:1.5b` — генерация ответов
- **ChromaDB** — локальная векторная база знаний (10 документов)
- **Flask** — веб-чат на http://127.0.0.1:8080

## Структура

```
demexam_helper/
├── rag_bot.py              # RAG-помощник (Flask + ChromaDB + Ollama)
├── knowledge_base/         # 10 txt-файлов с материалами демэкзамена
│   ├── 01_demexam_overview.txt
│   ├── 02_nlp_pipeline.txt
│   ├── 03_rag_theory.txt
│   ├── 04_telegram_bot.txt
│   ├── 05_finetuning.txt
│   ├── 06_git.txt
│   ├── 07_sql.txt
│   ├── 08_matrix_calibration.txt
│   ├── 09_code_examples.txt
│   └── 10_experts_criteria.txt
├── .gitignore
└── README.md
```

## Запуск

1. Установить зависимости:
   ```
   python -m pip install flask requests chromadb
   ```
2. Установить и запустить Ollama с моделью:
   ```
   ollama pull qwen2.5:1.5b
   ollama serve
   ```
3. Запустить помощника:
   ```
   python rag_bot.py
   ```
4. Открыть в браузере: **http://127.0.0.1:8080**

## Как это работает

1. **Индексация**: 10 текстов загружаются в ChromaDB (`collection.upsert`), превращаются в эмбеддинги.
2. **Поиск**: вопрос пользователя ищется по смыслу, берутся 2 ближайших документа.
3. **Генерация**: найденный контекст + вопрос отправляются в `qwen2.5:1.5b` через Ollama API.

Пример запроса:
```
POST http://127.0.0.1:8080/ask
{"question": "Что такое RAG?"}
```

Ответ содержит поля `answer` и `sources` (имена использованных файлов).
