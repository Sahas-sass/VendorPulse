A flash flood or a bus strike can empty a Colombo market for two days. For a street vendor who lives on today's takings, that's often the difference between restocking and going to a money-lender at 10–20% a week.

Today's support usually arrives after the damage, once the predatory loan has already been taken.

So we built VendorPulse 📲

VendorPulse is an early-warning app that predicts cash-flow collapse in street markets 24–72 hours ahead, so zero-interest bridge capital reaches vendors before the disruption hits.

How it works:
🌧️ Sense: it reads live rain forecasts and Sri Lankan news feeds every 10 minutes
🧠 Predict: a neural network scores each market zone for the next three trading days, giving a collapse probability and how deep the foot-traffic drop could go (P50 / P90)
🔍 Explain: every forecast shows why, e.g. "78 mm rain forecast: +97 risk points"
💸 Act: field coordinators authorize bridge loans in the app and track each one from authorized to dispatched to completed, with a full audit trail

On a held-out test period, the model caught every collapse day with a 0.2% false-alarm rate. Traditional forecasting (ARIMA) never raised a single alert, because it only looks at past sales and can't see a storm coming. These numbers come from a simulated dataset calibrated to Colombo's monsoon seasons; validating on real field data is our next step.

Under the hood:
• Mobile: React Native + Expo, OpenStreetMap risk map, secure sign-in, risk alerts
• Backend: FastAPI on Render, Supabase (PostgreSQL)
• ML: multi-horizon quantile network trained in PyTorch, served in NumPy
• Data: OpenWeatherMap / Open-Meteo, RSS + NLP for civic disruptions

The code is open source 👇
🔗 https://github.com/Sahas-sass/VendorPulse

Built by Team Nexio. We'd love feedback, especially from anyone working in micro-finance, NGOs or urban resilience in Sri Lanka.

#VendorPulse #MachineLearning #AIForGood #SocialImpact #FinancialInclusion #SriLanka #Colombo #ReactNative #Expo #FastAPI #Supabase #PyTorch #MobileAppDevelopment #ClimateResilience #DataScience
