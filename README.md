# HireSense AI

AI-powered mock interview platform built with Streamlit, OpenRouter (Nemotron), Supabase, Whisper, and Edge-TTS.

## Features

- Resume parsing from **PDF, DOCX, and TXT** (name, skills, education, experience, projects, technologies)
- Adaptive interview question generation via OpenRouter / Nemotron
- Voice and text interview modes with TTS question playback
- Whisper speech-to-text for voice answers
- AI evaluation: communication, grammar, technical, keyword match, confidence, completeness
- Adaptive follow-up questions
- Learning roadmap with priority skills, weekly plan, resources, and practice plan
- Dark-themed Plotly dashboard with radar, gauge, and weak-skills charts
- Interview history via Supabase
- Camera proctoring with optional MediaPipe eye-contact estimation
- Anti-cheating warnings (no face, multiple faces, look-away)
- ReportLab PDF report download

## Requirements

- Python 3.11+ (3.13 recommended)
- OpenRouter API key
- Supabase project (optional but recommended for persistence)
- Microphone access for voice mode
- Camera access for proctoring (optional)

## Quick Start

### 1. Create virtual environment

```bash
cd HireSense-AI
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS/Linux
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

Optional proctoring enhancement (eye-contact via FaceMesh):

```bash
pip install mediapipe
```

### 3. Configure environment

Create or edit `.env` in the project root:

```env
OPENROUTER_API_KEY=your_openrouter_api_key
OPENROUTER_BASE_URL=https://openrouter.ai/api/v1
MODEL_NAME=nvidia/nemotron-3-ultra-550b-a55b:free

SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your_supabase_anon_key
SUPABASE_SERVICE_KEY=your_supabase_service_role_key

WHISPER_MODEL=base
WHISPER_DEVICE=cpu
WHISPER_COMPUTE_TYPE=int8
```

### 4. Create Supabase tables

In the Supabase SQL Editor, run:

```sql
create extension if not exists "pgcrypto";

create table if not exists users (
  id uuid primary key default gen_random_uuid(),
  email text unique not null,
  full_name text,
  created_at timestamptz default now()
);

create table if not exists resumes (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete set null,
  file_path text not null,
  name text,
  skills jsonb default '[]'::jsonb,
  technologies jsonb default '[]'::jsonb,
  education jsonb default '[]'::jsonb,
  projects jsonb default '[]'::jsonb,
  experience jsonb default '[]'::jsonb,
  raw_text text,
  created_at timestamptz default now()
);

create table if not exists interview_sessions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete set null,
  resume_id uuid references resumes(id) on delete set null,
  company text,
  role text,
  difficulty text,
  interview_mode text,
  question_count int default 5,
  status text default 'in_progress',
  created_at timestamptz default now()
);

create table if not exists questions (
  id uuid primary key default gen_random_uuid(),
  session_id uuid references interview_sessions(id) on delete cascade,
  question_text text not null,
  question_order int not null,
  is_follow_up boolean default false,
  created_at timestamptz default now()
);

create table if not exists answers (
  id uuid primary key default gen_random_uuid(),
  question_id uuid references questions(id) on delete cascade,
  answer_text text,
  transcript text,
  input_mode text,
  created_at timestamptz default now()
);

create table if not exists scores (
  id uuid primary key default gen_random_uuid(),
  answer_id uuid references answers(id) on delete cascade,
  overall numeric,
  communication numeric,
  grammar numeric,
  technical numeric,
  keyword_match numeric,
  confidence numeric,
  completeness numeric,
  strengths jsonb default '[]'::jsonb,
  weak_areas jsonb default '[]'::jsonb,
  feedback text,
  created_at timestamptz default now()
);

create table if not exists reports (
  id uuid primary key default gen_random_uuid(),
  session_id uuid references interview_sessions(id) on delete cascade,
  report_path text,
  summary_data jsonb,
  roadmap_data jsonb,
  created_at timestamptz default now()
);

alter table users enable row level security;
alter table resumes enable row level security;
alter table interview_sessions enable row level security;
alter table questions enable row level security;
alter table answers enable row level security;
alter table scores enable row level security;
alter table reports enable row level security;

create policy "Allow anon read write users" on users for all using (true) with check (true);
create policy "Allow anon read write resumes" on resumes for all using (true) with check (true);
create policy "Allow anon read write sessions" on interview_sessions for all using (true) with check (true);
create policy "Allow anon read write questions" on questions for all using (true) with check (true);
create policy "Allow anon read write answers" on answers for all using (true) with check (true);
create policy "Allow anon read write scores" on scores for all using (true) with check (true);
create policy "Allow anon read write reports" on reports for all using (true) with check (true);
```

If you already created tables, add new columns:

```sql
alter table resumes add column if not exists technologies jsonb default '[]'::jsonb;
alter table resumes add column if not exists education jsonb default '[]'::jsonb;
alter table interview_sessions add column if not exists question_count int default 5;
alter table scores add column if not exists confidence numeric;
alter table scores add column if not exists completeness numeric;
```

### 5. Run the app

```bash
streamlit run app.py
```

Open `http://localhost:8501`.

## Application Flow

1. **Home** – Landing page
2. **Upload Resume** – Parse PDF / DOCX / TXT
3. **Interview Setup** – Company, role, difficulty, length, mode
4. **Live Interview** – TTS questions, mic/text answers, proctoring, evaluation, follow-ups
5. **Results Dashboard** – Charts, roadmap, history, PDF download

## Project Structure

```
HireSense-AI/
  app.py
  .env
  requirements.txt
  README.md
  .gitignore
  assets/
  modules/
    resume_parser.py
    question_generator.py
    speech_to_text.py
    text_to_speech.py
    evaluator.py
    dashboard.py
    report_generator.py
    supabase_client.py
    nemotron_client.py
    utils.py
  uploads/
  reports/
  temp/
```

## Troubleshooting

- **OpenRouter errors**: verify `OPENROUTER_API_KEY` and `MODEL_NAME` in `.env`.
- **Supabase errors**: run the SQL schema above; the app works locally without Supabase.
- **Mic not working**: use Text mode or allow microphone access in the browser.
- **TTS fails offline**: install `pyttsx3` (included in requirements) for offline fallback.
- **Whisper slow on first run**: model download can take ~1 minute on CPU.
- **MediaPipe unavailable**: proctoring falls back to OpenCV face detection automatically.
