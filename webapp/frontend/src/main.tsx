import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import './index.css'

// Initialize Telegram Web App
if (typeof window !== 'undefined' && window.Telegram?.WebApp) {
  const tg = window.Telegram.WebApp;
  
  // Enable closing confirmation
  tg.enableClosingConfirmation();
  
  // Expand the web app to full height
  tg.expand();
  
  // Set header color to match theme
  tg.setHeaderColor('#3B82F6');
  
  // Ready to show the web app
  tg.ready();
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
