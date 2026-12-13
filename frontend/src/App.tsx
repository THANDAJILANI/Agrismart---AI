import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { ProtectedRoute } from './components/ProtectedRoute';
import { DashboardLayout } from './layouts/DashboardLayout';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { ForgotPasswordPage } from './pages/ForgotPasswordPage';
import { DashboardPage } from './pages/DashboardPage';
import { FarmsPage } from './pages/FarmsPage';
import { DiseaseDetectionPage } from './pages/DiseaseDetectionPage';
import { DiseaseHistoryPage } from './pages/DiseaseHistoryPage';
import { SoilAnalysisPage } from './pages/SoilAnalysisPage';
import { CropRecommendationPage } from './pages/CropRecommendationPage';
import { YieldPredictionPage } from './pages/YieldPredictionPage';
import { IrrigationPage } from './pages/IrrigationPage';
import { WeatherPage } from './pages/WeatherPage';
import { MarketplacePage } from './pages/MarketplacePage';
import { LogbookPage } from './pages/LogbookPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { AssistantPage } from './pages/AssistantPage';
import { NotificationsPage } from './pages/NotificationsPage';
import { ProfilePage } from './pages/ProfilePage';

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />

          <Route element={<ProtectedRoute />}>
            <Route element={<DashboardLayout />}>
              <Route path="/dashboard" element={<DashboardPage />} />
              <Route path="/farms" element={<FarmsPage />} />
              <Route path="/disease-detection" element={<DiseaseDetectionPage />} />
              <Route path="/disease-history" element={<DiseaseHistoryPage />} />
              <Route path="/soil-analysis" element={<SoilAnalysisPage />} />
              <Route path="/crop-recommendation" element={<CropRecommendationPage />} />
              <Route path="/yield-prediction" element={<YieldPredictionPage />} />
              <Route path="/irrigation" element={<IrrigationPage />} />
              <Route path="/weather" element={<WeatherPage />} />
              <Route path="/marketplace" element={<MarketplacePage />} />
              <Route path="/logbook" element={<LogbookPage />} />
              <Route path="/analytics" element={<AnalyticsPage />} />
              <Route path="/assistant" element={<AssistantPage />} />
              <Route path="/notifications" element={<NotificationsPage />} />
              <Route path="/profile" element={<ProfilePage />} />
            </Route>
          </Route>

          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
