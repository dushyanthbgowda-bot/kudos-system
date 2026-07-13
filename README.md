# Kudos System

Internal employee kudos feature built from an approved specification.

## Run

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open the local Flask address shown in the terminal and select a demo employee.

## Test

```bash
python -m unittest discover -s tests -v
```

## Repository setup

```bash
git init
git add .
git commit -m "Initial commit: implement Kudos system"
git branch -M main
git remote add origin YOUR_PUBLIC_REPOSITORY_URL
git push -u origin main
```
