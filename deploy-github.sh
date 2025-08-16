#!/bin/bash

# 🚀 Quick Deploy to GitHub - devavijha/Fetch-Data
echo "🚀 Setting up GitHub deployment for Shopify Insights Fetcher..."

# Navigate to project root
cd "$(dirname "$0")"

# Initialize git if not already done
if [ ! -d ".git" ]; then
    echo "📦 Initializing Git repository..."
    git init
fi

# Add all files
echo "📁 Adding all project files..."
git add .

# Commit with descriptive message
echo "💾 Committing changes..."
git commit -m "🎉 Shopify Insights Fetcher - Complete Full-Stack Application

✅ Features:
- FastAPI backend with async processing
- React frontend with modern UI  
- Web scraping for 90+ products extraction
- Complete policy and FAQ extraction
- Social media handles detection
- Contact information parsing
- Production-ready deployment configs

🚀 Ready for:
- Railway deployment
- Heroku deployment  
- Render.com hosting
- Replit demos

📊 Test Results:
- Successfully extracted 91 products from memy.co.in
- Processing time: ~91 seconds
- Complete brand context analysis
- All policies and social handles detected

💼 Portfolio-ready full-stack application!"

# Set main branch
echo "🌿 Setting main branch..."
git branch -M main

# Add remote origin
echo "🔗 Connecting to GitHub repo..."
git remote remove origin 2>/dev/null || true
git remote add origin https://github.com/devavijha/Fetch-Data.git

# Push to GitHub
echo "🚀 Pushing to GitHub..."
if git push -u origin main; then
    echo ""
    echo "🎉 SUCCESS! Your code is now on GitHub!"
    echo ""
    echo "🌐 Repository: https://github.com/devavijha/Fetch-Data"
    echo ""
    echo "🚀 Next Steps for Deployment:"
    echo "1. Railway: https://railway.app → Deploy from GitHub repo"
    echo "2. Render: https://render.com → New Web Service"
    echo "3. Replit: https://replit.com → Import from GitHub"
    echo ""
    echo "Your Shopify Insights Fetcher is ready to go live! 🌟"
else
    echo "❌ Push failed. You might need to:"
    echo "1. Check GitHub credentials"
    echo "2. Ensure the repo exists: https://github.com/devavijha/Fetch-Data"
    echo "3. Try: git push --set-upstream origin main --force"
fi
