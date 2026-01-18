FROM python:3.10-slim

# set working directory
WORKDIR /app

# install dependency
COPY requirements.txt .
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu -r requirements.txt


# copy seluruh backend
COPY . .

# jalankan aplikasi
CMD ["python", "main.py"]
