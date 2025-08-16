#!/bin/bash

echo "🚀 Deploying Shopify Insights Fetcher to Heroku"
echo "================================================"

# Check if Heroku CLI is installed
if ! command -v heroku &> /dev/null; then
    echo "❌ Heroku CLI is not installed. Please install it first:"
    echo "   https://devcenter.heroku.com/articles/heroku-cli"
    exit 1
fi

# Check if user is logged in to Heroku
if ! heroku auth:whoami &> /dev/null; then
    echo "🔐 Please login to Heroku:"
    heroku login
fi

echo "📦 Creating Heroku app..."
APP_NAME="shopify-insights-$(date +%s)"
heroku create $APP_NAME

echo "🗄️ Adding Heroku Postgres database..."
heroku addons:create heroku-postgresql:mini -a $APP_NAME

echo "🔧 Setting environment variables..."
heroku config:set DEBUG=False -a $APP_NAME
heroku config:set SCRAPING_DELAY=2.0 -a $APP_NAME
heroku config:set MAX_RETRIES=3 -a $APP_NAME

echo "📤 Deploying to Heroku..."
git init
git add .
git commit -m "Initial deployment"
heroku git:remote -a $APP_NAME
git push heroku main

echo "🎉 Deployment complete!"
echo "🌐 Your app is live at: https://$APP_NAME.herokuapp.com"
echo "📚 API docs: https://$APP_NAME.herokuapp.com/docs"

# Open the app in browser
heroku open -a $APP_NAME
