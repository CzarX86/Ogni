import { initializeApp } from "firebase/app";
import { getAuth, connectAuthEmulator } from "firebase/auth";
import {
  getFirestore,
  initializeFirestore,
  persistentLocalCache,
  persistentMultipleTabManager,
  connectFirestoreEmulator,
  type Firestore
} from "firebase/firestore";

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
let dbInstance: Firestore;
const usePersistentFirestoreCache = import.meta.env.VITE_FIREBASE_ENABLE_PERSISTENT_CACHE === 'true';

if (usePersistentFirestoreCache) {
  try {
    dbInstance = initializeFirestore(app, {
      localCache: persistentLocalCache({ tabManager: persistentMultipleTabManager() })
    });
  } catch (err) {
    console.warn("⚠️ Firestore persistence unavailable, falling back to memory cache.", err);
    dbInstance = getFirestore(app);
  }
} else {
  dbInstance = getFirestore(app);
  console.log("🧠 Firestore running with in-memory cache (persistent cache disabled).");
}
export const db = dbInstance;

// Auto-connect to emulators if project ID starts with 'demo-'
if (import.meta.env.VITE_FIREBASE_PROJECT_ID?.startsWith('demo-')) {
    connectAuthEmulator(auth, "http://localhost:9099");
    connectFirestoreEmulator(db, "localhost", 8080);
    console.log("🚀 Connected to Firebase Emulators");
} else {
    console.log("☁️ Connected to Production Firebase");
}

// Persistent local cache is opt-in via VITE_FIREBASE_ENABLE_PERSISTENT_CACHE=true.

export default app;
