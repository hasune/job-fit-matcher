# E2E 러너: 앱 + pytest + Playwright(Chromium, 메일 HTML 스크린샷)
FROM mcr.microsoft.com/playwright/python:v1.49.0-noble
ENV PIP_BREAK_SYSTEM_PACKAGES=1 PIP_DISABLE_PIP_VERSION_CHECK=1 PYTHONDONTWRITEBYTECODE=1
RUN pip install --no-cache-dir "python-dotenv>=1.0" "pyyaml>=6.0" "pypdf>=4.0" "python-docx>=1.1" \
      "pytest>=8" "playwright==1.49.0" uv \
 && apt-get update && apt-get install -y --no-install-recommends fonts-noto-cjk cron && rm -rf /var/lib/apt/lists/*
WORKDIR /repo
