FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Default: full offline demo (generate -> validate -> oracle/random -> report -> mutation tests)
CMD ["sh", "-c", "python -m eyebench demo && python -m eyebench validate && pytest -q"]
