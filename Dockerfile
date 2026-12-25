# Callaway Overhead Door Chatbot - Cloud Run Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .
COPY index.html .

# Environment variables (set these in Cloud Run)
# GEMINI_API_KEY - Your Gemini API key
# DEFAULT_PROVIDER - gemini, openai, anthropic, or local
# PORT - Default 8080

# Expose port (Cloud Run uses PORT env variable)
EXPOSE 8080

# Run the application
CMD ["python", "main.py"]
