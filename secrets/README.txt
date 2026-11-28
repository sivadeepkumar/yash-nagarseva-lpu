Private files for the server. Never commit or share these.

firebase-service-account.json  ->  enables push notifications to the mobile app
  (Firebase console > Project settings > Service accounts > Generate new private key)
  Then set in .env:  PUSH_ENABLED=true  and  FCM_PROJECT_ID=<your project id>
