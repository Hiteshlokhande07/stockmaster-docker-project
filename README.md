# StockMaster — Inventory Management System

A responsive inventory dashboard with product CRUD, stock alerts, search, and summary cards.

## Architecture
Browser → Nginx frontend (8081) → Flask API (5001) → MySQL (3306)

Services communicate over a custom Docker bridge network. MySQL stores its data in a named Docker volume. Redis is included as an optional cache service for extension exercises.

## Features
- Add, edit, and delete products
- Track SKU, category, quantity, price and reorder level
- Low-stock alerts
- Search and category filtering
- Inventory value and product statistics
- MySQL persistence
- Optional Redis service for future caching practice

## Requirements
Ubuntu / Linux with Docker Engine. For manual deployment, run commands from this project directory.

## Manual Docker deployment (learn this first)

### 1. Build application images
```bash
sudo docker build -t stockmaster-api:v1 ./backend
sudo docker build -t stockmaster-web:v1 ./frontend
```

### 2. Create a network and persistent volume
```bash
sudo docker network create stockmaster-net
sudo docker volume create stockmaster-mysql-data
```

### 3. Start MySQL
```bash
sudo docker run -d \
  --name stockmaster-db \
  --network stockmaster-net \
  -e MYSQL_ROOT_PASSWORD=change_root_password \
  -e MYSQL_DATABASE=stockmaster \
  -e MYSQL_USER=stockuser \
  -e MYSQL_PASSWORD=change_stock_password \
  -v stockmaster-mysql-data:/var/lib/mysql \
  --health-cmd="mysqladmin ping -h 127.0.0.1 -uroot -pchange_root_password" \
  --health-interval=10s --health-timeout=5s --health-retries=10 \
  --restart unless-stopped \
  mysql:8.4
```

### 4. (Optional) Start Redis
```bash
sudo docker run -d \
  --name stockmaster-cache \
  --network stockmaster-net \
  --restart unless-stopped \
  redis:7-alpine
```
Redis is included for learning and is not required by the starter API.

### 5. Start the API
```bash
sudo docker run -d \
  --name stockmaster-api \
  --network stockmaster-net \
  -e DB_HOST=stockmaster-db \
  -e DB_NAME=stockmaster \
  -e DB_USER=stockuser \
  -e DB_PASSWORD=change_stock_password \
  -p 5001:5000 \
  --restart unless-stopped \
  stockmaster-api:v1
```

### 6. Start the frontend
```bash
sudo docker run -d \
  --name stockmaster-web \
  --network stockmaster-net \
  -p 8081:80 \
  --restart unless-stopped \
  stockmaster-web:v1
```

Open `http://YOUR_EC2_PUBLIC_IP:8081`. Add inbound TCP 8081 to your EC2 security group. Do not publish MySQL or Redis ports publicly.

### 7. Verify
```bash
sudo docker ps
sudo docker network inspect stockmaster-net
sudo docker volume inspect stockmaster-mysql-data
sudo docker logs stockmaster-api
curl http://localhost:5001/health
```

### 8. Persistence exercise
Add products, remove and recreate only the MySQL container using the same `docker run` command, then restart the API. Products should remain because the named volume was retained.

### 9. Cleanup
```bash
sudo docker rm -f stockmaster-web stockmaster-api stockmaster-db stockmaster-cache
sudo docker network rm stockmaster-net
```
The cache container can be omitted from the cleanup command if you did not start it. Keep the volume to preserve data. To delete the data permanently:
```bash
sudo docker volume rm stockmaster-mysql-data
```

## Docker Compose (after manual deployment)
```bash
sudo docker compose up -d --build
sudo docker compose ps
sudo docker compose logs -f
sudo docker compose down
```
`sudo docker compose down -v` deletes the named database volume and its data.

## Interview topics to explain
- Why the frontend, API and database run in separate containers
- How Docker DNS resolves `stockmaster-db` on the user-defined network
- Difference between image, container, network and volume
- Why database data belongs in a named volume
- Why database ports are not exposed to the public internet
- How to inspect logs, health and container status
