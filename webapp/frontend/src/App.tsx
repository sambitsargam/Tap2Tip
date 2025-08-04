import { useState, useEffect } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { TelegramProvider } from './contexts/TelegramContext';
import { ApiProvider } from './contexts/ApiContext';
import HomePage from './pages/HomePage';
import TipPage from './pages/TipPage';
import LeaderboardPage from './pages/LeaderboardPage';
import ProfilePage from './pages/ProfilePage';
import CreatorRegisterPage from './pages/CreatorRegisterPage';
import Navigation from './components/Navigation';
import LoadingScreen from './components/LoadingScreen';
import ErrorBoundary from './components/ErrorBoundary';

function App() {
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    // Initialize app
    const initApp = async () => {
      try {
        // Wait for Telegram Web App to be ready
        if (window.Telegram?.WebApp) {
          window.Telegram.WebApp.ready();
        }
        
        // Simulate app initialization
        await new Promise(resolve => setTimeout(resolve, 1000));
        
        setIsLoading(false);
      } catch (error) {
        console.error('Failed to initialize app:', error);
        setIsLoading(false);
      }
    };

    initApp();
  }, []);

  if (isLoading) {
    return <LoadingScreen />;
  }

  return (
    <ErrorBoundary>
      <TelegramProvider>
        <ApiProvider>
          <Router>
            <div className="min-h-screen telegram-bg">
              <main className="pb-16">
                <Routes>
                  <Route path="/" element={<HomePage />} />
                  <Route path="/tip" element={<TipPage />} />
                  <Route path="/tip/:username" element={<TipPage />} />
                  <Route path="/leaderboard" element={<LeaderboardPage />} />
                  <Route path="/profile" element={<ProfilePage />} />
                  <Route path="/register" element={<CreatorRegisterPage />} />
                </Routes>
              </main>
              <Navigation />
            </div>
          </Router>
        </ApiProvider>
      </TelegramProvider>
    </ErrorBoundary>
  );
}

export default App;
