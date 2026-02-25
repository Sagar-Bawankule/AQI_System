# AI-Based Air Quality & Health Prediction System

A comprehensive air quality monitoring and health prediction system with real-time data visualization, AI-powered forecasting, and health risk assessment.

![Dashboard Preview](docs/dashboard-preview.png)

## 🌟 Features

### Core Features
- **Real-time AQI Monitoring**: Live air quality data from multiple cities
- **AI-Powered Forecasting**: Machine learning models for AQI prediction
- **Health Risk Assessment**: AI classification of health risks based on pollution levels
- **Interactive Map**: Geo-visualization of air quality across India
- **Historical Trends**: Analyze pollution patterns over time
- **Alert System**: Notifications when AQI exceeds danger thresholds

### Data Sources
- CSV data with historical air quality records
- OpenWeatherMap Air Pollution API
- NASA GEOS-CF API (optional)
- CPCB (Central Pollution Control Board) India API

### Tech Stack
| Component | Technology |
|-----------|------------|
| Frontend | Next.js 14, TypeScript, Tailwind CSS |
| Backend | Python FastAPI |
| Database | MongoDB |
| ML | Scikit-learn (Random Forest, Decision Tree) |
| Charts | Recharts |
| Auth | JWT |

## 🚀 Getting Started

### Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **MongoDB** (local or Atlas)

### Installation

#### 1. Clone the Repository
```bash
git clone https://github.com/your-repo/aqi-system.git
cd aqi-system
```

#### 2. Setup Backend
```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file and configure
cp .env.example .env
# Edit .env with your settings
```

#### 3. Setup Frontend
```bash
cd frontend

# Install dependencies
npm install

# Create environment file
echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > .env.local
```

#### 4. Start MongoDB
```bash
# If using local MongoDB
mongod

# Or use MongoDB Atlas (update MONGODB_URL in backend/.env)
```

#### 5. Load Data
```bash
cd backend
python scripts/load_data.py
```

#### 6. Run the Application

**Terminal 1 - Backend:**
```bash
cd backend
python main.py
# Or: uvicorn main:app --reload
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

#### 7. Access the Application
- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

#### 8. Push Your Changes (Git Workflow)
Once you've made changes to the code, you can save and push them back to your repository:

```bash
# 1. Stage all your changes
git add .

# 2. Commit your changes with a descriptive message
git commit -m "Your commit message here"

# 3. Push changes to the main branch
git push origin main
```

### Admin Access
The application is fully public - all AQI data, forecasts, and health information can be accessed without login.

Admin credentials (for data management, model training, etc.):
- **Username**: admin
- **Password**: admin123

Access the admin portal via the footer link or directly at `/login`.

## 🐳 Docker Deployment

```bash
# Build and run all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## 📊 API Endpoints

### Public Endpoints (No Authentication Required)
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/data/dashboard-stats` | Dashboard overview |
| GET | `/api/data/cities` | List all cities |
| GET | `/api/data/city/{city}/current` | Current city AQI |
| GET | `/api/data/city/{city}/history` | Historical data |
| GET | `/api/data/live-aqi` | Live AQI from all cities |
| GET | `/api/predictions/forecast/{city}` | AQI forecast |
| GET | `/api/predictions/health-risk/{city}` | Health risk assessment |
| GET | `/api/predictions/alerts` | Active AQI alerts |

### Admin-Only Endpoints (Requires Authentication)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/login` | Admin login |
| POST | `/api/auth/register` | Register new user (admin) |
| GET | `/api/auth/me` | Get current admin info |
| POST | `/api/data/upload-csv` | Upload CSV data |
| POST | `/api/data/refresh` | Refresh external data |
| POST | `/api/predictions/train/aqi` | Train AQI model |
| POST | `/api/predictions/train/health` | Train health model |

## 🔧 Configuration

### API Keys (Optional)
Add these to `backend/.env` for external data:

```env
OPENWEATHERMAP_API_KEY=your_key_here
NASA_API_KEY=your_key_here
CPCB_API_KEY=your_key_here
```

### AQI Thresholds
Customize in `backend/app/core/config.py`:

```python
AQI_THRESHOLDS = {
    "good": (0, 50),
    "satisfactory": (51, 100),
    "moderate": (101, 200),
    "poor": (201, 300),
    "very_poor": (301, 400),
    "severe": (401, 500)
}
```

## 🧠 Machine Learning Models

### AQI Forecasting
- **Model**: Random Forest Regressor
- **Features**: PM2.5, PM10, NO2, CO, O3, SO2, NH3, hour, day_of_week, month
- **Metrics**: R², RMSE, MAE

### Health Risk Classification
- **Model**: Decision Tree Classifier
- **Classes**: Low, Moderate, High, Severe
- **Metrics**: Accuracy, Precision, Recall

### Training Models
```bash
# Via API (admin only)
curl -X POST "http://localhost:8000/api/predictions/train/aqi" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 📁 Project Structure

```
AQI_system/
├── backend/
│   ├── app/
│   │   ├── api/           # API routes
│   │   ├── core/          # Config, database, security
│   │   ├── models/        # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   └── ml/            # ML models
│   ├── scripts/           # Utility scripts
│   ├── main.py            # FastAPI app
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── app/           # Next.js pages
│   │   ├── components/    # React components
│   │   └── lib/           # Utilities
│   └── package.json
├── docker-compose.yml
└── README.md
```

## 🌐 Deployment to Render

### Backend
1. Create new Web Service
2. Connect GitHub repo
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables

### Frontend
1. Create new Static Site (or Web Service for SSR)
2. Connect GitHub repo
3. Build Command: `npm run build`
4. Publish Directory: `.next` (or use Start Command for SSR)

### MongoDB
Use MongoDB Atlas for production:
1. Create free cluster at https://www.mongodb.com/atlas
2. Get connection string
3. Update `MONGODB_URL` in Render environment

## 📝 License

MIT License - feel free to use for personal or commercial projects.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📧 Support

For issues or questions, please open a GitHub issue.
