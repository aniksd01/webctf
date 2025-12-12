FROM python:3.9-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
# Create database folder permissions if needed, 
# but for sqlite in current dir, this is fine.
EXPOSE 5001
CMD ["python", "app.py"]