#!/bin/bash

# Shopify Insights Fetcher - Setup Script
echo "🚀 Setting up Shopify Insights Fetcher Enhanced"
echo "================================================"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.9+ and try again."
    exit 1
fi

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is not installed. Please install Node.js 16+ and try again."
    exit 1
fi

# Check if MySQL is installed
if ! command -v mysql &> /dev/null; then
    echo "⚠️  MySQL is not installed. You can:"
    echo "   1. Install MySQL locally"
    echo "   2. Use Docker (recommended): docker run --name mysql -e MYSQL_ROOT_PASSWORD=rootpassword -e MYSQL_DATABASE=shopify_insights -p 3306:3306 -d mysql:8.0"
    echo "   3. Use a cloud MySQL service"
fi

echo ""
echo "📦 Installing Backend Dependencies..."
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install --upgrade pip
pip install -r requirements.txt

echo "✅ Backend dependencies installed"

# Create environment file
if [ ! -f .env ]; then
    echo "📝 Creating environment file..."
    cp .env.example .env
    echo "⚠️  Please edit backend/.env file with your configuration"
fi

echo ""
echo "📦 Installing Frontend Dependencies..."
cd ../frontend
npm install
echo "✅ Frontend dependencies installed"

echo ""
echo "🎉 Setup completed successfully!"
echo ""
echo "📚 Next Steps:"
echo "1. Configure your database connection in backend/.env"
echo "2. Start the backend: cd backend && source venv/bin/activate && python -m uvicorn app.main:app --reload"
echo "3. Start the frontend: cd frontend && npm start"
echo "4. Visit http://localhost:3000 to use the application"
echo ""
echo "🐳 Alternative: Use Docker"
echo "   docker-compose up -d"
echo ""
echo "📖 For detailed instructions, see README.md"
