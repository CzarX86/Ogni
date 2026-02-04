import { initializeApp } from "firebase/app";
import { getAuth, connectAuthEmulator } from "firebase/auth";
import { getFirestore, enableIndexedDbPersistence, connectFirestoreEmulator } from "firebase/firestore";

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const db = getFirestore(app);

// Auto-connect to emulators if project ID starts with 'demo-'
if (import.meta.env.VITE_FIREBASE_PROJECT_ID?.startsWith('demo-')) {
    connectAuthEmulator(auth, "http://localhost:9099");
    connectFirestoreEmulator(db, "localhost", 8080);
    console.log("🚀 Connected to Firebase Emulators");
} else {
    console.log("☁️ Connected to Production Firebase");
}

// Enable offline persistence for better UX
enableIndexedDbPersistence(db).catch((err) => {
    if (err.code === 'failed-precondition') {
        console.warn('⚠️ Persistence failed: Multiple tabs open. Close other tabs and refresh.');
    } else if (err.code === 'unimplemented') {
        console.warn('⚠️ Persistence not available in this browser.');
    }
});

export default app;
