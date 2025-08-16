import React, { useState } from 'react';
import axios from 'axios';
import toast, { Toaster } from 'react-hot-toast';
import './App.css';

const API_BASE_URL = 'http://localhost:8000/api/v1';

function App() {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [insights, setInsights] = useState(null);
  const [includeCompetitors, setIncludeCompetitors] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!url) {
      toast.error('Please enter a valid Shopify store URL');
      return;
    }

    setLoading(true);
    setInsights(null);

    try {
      const response = await axios.post(`${API_BASE_URL}/scrape`, {
        website_url: url,
        include_competitor_analysis: includeCompetitors,
        force_refresh: false
      });

      if (response.data.success) {
        setInsights(response.data.data);
        toast.success(`Successfully scraped ${response.data.data.store_name}!`);
      } else {
        toast.error(response.data.error || 'Failed to scrape store');
      }
    } catch (error) {
      console.error('Scraping error:', error);
      if (error.response?.status === 400) {
        toast.error('Invalid URL or not a Shopify store');
      } else if (error.response?.status === 404) {
        toast.error('Website not found');
      } else {
        toast.error('An error occurred while scraping the store');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="App">
      <Toaster position="top-right" />
      
      <header className="App-header">
        <h1>🛍️ Shopify Store Insights Fetcher</h1>
        <p>Extract comprehensive insights from Shopify stores without using official APIs</p>
      </header>

      <main className="main-content">
        <div className="form-container">
          <form onSubmit={handleSubmit}>
            <div className="input-group">
              <label htmlFor="url">Shopify Store URL</label>
              <input
                type="url"
                id="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://example.com"
                required
              />
            </div>
            
            <div className="checkbox-group">
              <label>
                <input
                  type="checkbox"
                  checked={includeCompetitors}
                  onChange={(e) => setIncludeCompetitors(e.target.checked)}
                />
                Include competitor analysis (takes longer)
              </label>
            </div>

            <button 
              type="submit" 
              disabled={loading}
              className="submit-btn"
            >
              {loading ? '🔄 Analyzing...' : '🚀 Fetch Insights'}
            </button>
          </form>
        </div>

        {insights && (
          <div className="insights-container">
            <h2>📊 Store Insights for {insights.store_name}</h2>
            
            <div className="insights-grid">
              <div className="insight-card">
                <h3>📦 Products</h3>
                <div className="metric">
                  <span className="number">{insights.total_products}</span>
                  <span className="label">Total Products</span>
                </div>
                <div className="metric">
                  <span className="number">{insights.hero_products?.length || 0}</span>
                  <span className="label">Hero Products</span>
                </div>
              </div>

              <div className="insight-card">
                <h3>📱 Social Media</h3>
                <div className="social-handles">
                  {insights.social_handles?.map((handle, index) => (
                    <div key={index} className="social-handle">
                      <span className="platform">{handle.platform}</span>
                      <a href={handle.url} target="_blank" rel="noopener noreferrer">
                        {handle.handle || 'View Profile'}
                      </a>
                    </div>
                  ))}
                  {!insights.social_handles?.length && (
                    <p>No social handles found</p>
                  )}
                </div>
              </div>

              <div className="insight-card">
                <h3>❓ FAQs</h3>
                <div className="metric">
                  <span className="number">{insights.faqs?.length || 0}</span>
                  <span className="label">Questions Found</span>
                </div>
                {insights.faqs?.slice(0, 3).map((faq, index) => (
                  <div key={index} className="faq-item">
                    <strong>Q:</strong> {faq.question.substring(0, 100)}...
                  </div>
                ))}
              </div>

              <div className="insight-card">
                <h3>📋 Policies & Contact</h3>
                <div className="policies">
                  {insights.policies?.privacy_policy && <div className="policy-item">✅ Privacy Policy</div>}
                  {insights.policies?.return_policy && <div className="policy-item">✅ Return Policy</div>}
                  {insights.policies?.refund_policy && <div className="policy-item">✅ Refund Policy</div>}
                  {insights.contact_info?.emails?.length > 0 && (
                    <div className="policy-item">📧 {insights.contact_info.emails.length} Email(s)</div>
                  )}
                  {insights.contact_info?.phone_numbers?.length > 0 && (
                    <div className="policy-item">📞 {insights.contact_info.phone_numbers.length} Phone(s)</div>
                  )}
                </div>
              </div>
            </div>

            {insights.brand_context && (
              <div className="brand-context">
                <h3>🏪 Brand Information</h3>
                <div className="brand-details">
                  {insights.brand_context.description && (
                    <p><strong>Description:</strong> {insights.brand_context.description}</p>
                  )}
                  {insights.brand_context.mission && (
                    <p><strong>Mission:</strong> {insights.brand_context.mission}</p>
                  )}
                  {insights.brand_context.values?.length > 0 && (
                    <div>
                      <strong>Values:</strong>
                      <ul>
                        {insights.brand_context.values.map((value, index) => (
                          <li key={index}>{value}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {insights.product_catalog?.length > 0 && (
              <div className="products-section">
                <h3>🛍️ Sample Products</h3>
                <div className="products-grid">
                  {insights.product_catalog.slice(0, 6).map((product, index) => (
                    <div key={index} className="product-card">
                      <h4>{product.title}</h4>
                      <p className="price">${product.price}</p>
                      <p className="vendor">{product.vendor}</p>
                      {product.is_hero_product && <span className="hero-badge">⭐ Hero</span>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="raw-data">
              <details>
                <summary>🔍 View Raw Data (JSON)</summary>
                <pre>{JSON.stringify(insights, null, 2)}</pre>
              </details>
            </div>
          </div>
        )}
      </main>

      <footer>
        <p>Built for GenAI Developer Intern Assignment - Shopify Store Insights Fetcher</p>
        <p>Tech Stack: FastAPI + React + MySQL</p>
      </footer>
    </div>
  );
}

export default App;
