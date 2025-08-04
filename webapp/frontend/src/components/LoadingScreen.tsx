import React from 'react';

const LoadingScreen: React.FC = () => {
  return (
    <div className="min-h-screen flex items-center justify-center telegram-bg">
      <div className="text-center">
        <div className="w-16 h-16 mx-auto mb-4 border-4 border-primary-200 border-t-primary-600 rounded-full animate-spin"></div>
        <h2 className="text-xl font-semibold text-gray-800 mb-2">Tap2Tip</h2>
        <p className="text-gray-600">Loading your tipping experience...</p>
      </div>
    </div>
  );
};

export default LoadingScreen;
