# Use an official Python runtime as a parent image. Alpine is lightweight.
FROM python:3.11-slim-bookworm

# Set the working directory in the container
WORKDIR /app

# Copy the requirements file into the container
COPY requirements.txt .

# Install any dependencies specified in requirements.txt.  Add --no-cache-dir for smaller image size
RUN pip install --no-cache-dir -r requirements.txt

# Copy the application code into the container
COPY fast_api_demo.py .

# Expose the port that FastAPI will listen on.  Default FastAPI port is 8000.
EXPOSE 8000

# Command to run the application.  Use uvicorn with reload for development.
CMD ["uvicorn", "fast_api_demo:app", "--host", "0.0.0.0", "--port", "8000"]