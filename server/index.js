require('dotenv').config();
const express = require('express');
const mongoose = require('mongoose');
const cors = require('cors');
const helmet = require('helmet');
const mongoSanitize = require('express-mongo-sanitize');
const http = require('http');
const { Server } = require('socket.io');
const { generalLimiter } = require('./middleware/rateLimiter');

const app = express();
const server = http.createServer(app);

// ─── Hardened CORS — allowlist-based (VULN-032) ───────────────────────────
const allowedOrigins = process.env.CORS_ORIGIN
  ? process.env.CORS_ORIGIN.split(',')
  : ['http://localhost:5173', 'http://localhost:3000'];

const corsOptions = {
  origin: (origin, callback) => {
    // Allow server-to-server calls (no origin) and listed origins
    if (!origin || allowedOrigins.includes(origin)) return callback(null, true);
    callback(new Error(`CORS: origin '${origin}' not allowed`));
  },
  credentials: true,
  methods: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'],
  allowedHeaders: ['Content-Type', 'Authorization', 'Idempotency-Key']
};

const io = new Server(server, {
  cors: {
    origin: allowedOrigins,
    methods: ['GET', 'POST', 'PATCH', 'PUT', 'DELETE']
  }
});

// ─── Core Middleware ──────────────────────────────────────────────────────
// Security headers — OWASP Top 10 / VULN-032
app.use(helmet({
  contentSecurityPolicy: {
    directives: {
      defaultSrc: ["'self'"],
      imgSrc: ["'self'", 'data:', 'https://res.cloudinary.com'],
      connectSrc: ["'self'", ...allowedOrigins]
    }
  }
}));

app.use(cors(corsOptions));

// Express 5 strict-routing fix for global OPTIONS preflight
app.use((req, res, next) => {
  if (req.method === 'OPTIONS') {
    return cors(corsOptions)(req, res, () => {
        res.sendStatus(204); // Terminate preflight request successfully
    });
  }
  next();
});

app.use(express.json({ limit: '10mb' }));
// Prevent MongoDB operator injection ($ and . in keys) — OWASP
// Custom wrapper because express-mongo-sanitize breaks Express 5 req.query getters
const sanitize = require('express-mongo-sanitize').sanitize;
app.use((req, res, next) => {
  if (req.body) req.body = sanitize(req.body, { replaceWith: '_' });
  if (req.params) req.params = sanitize(req.params, { replaceWith: '_' });
  // Joi handles query param validation aggressively, so we skip rewriting req.query
  next();
});


// General rate limiter on all API routes — 100/min/user
app.use('/api/', generalLimiter);

// Database Connection with improved error handling & Memory Server fallback
const connectDB = async () => {
  const uri = process.env.MONGODB_URI || 'mongodb://127.0.0.1:27017/civic-lens';
  try {
    await mongoose.connect(uri, { serverSelectionTimeoutMS: 15000 });
    await require('./services/submissionGuards').initializeGuards();
    await require('./services/rateWindows').initialize();
    await require('./services/liveEvents').initialize(io);
    console.log('MongoDB connected');
  } catch (err) {
    console.error('MongoDB startup failed', err.name, err.code);
    process.exit(1);
  }
};
const connected = connectDB();

// Handle MongoDB connection errors after initial connection
mongoose.connection.on('error', (err) => {
  console.error('❌ MongoDB runtime error:', err);
});

mongoose.connection.on('disconnected', () => {
  console.warn('⚠️  MongoDB disconnected. Connection lost.');
});

mongoose.connection.on('reconnected', () => {
  console.log('✅ MongoDB reconnected successfully');
});

// Make io available globally for controllers
global.io = io;

// Routes
const authRoutes = require('./routes/authRoutes');
const complaintRoutes = require('./routes/complaintRoutes');
const emergencyRoutes = require('./routes/emergencyRoutes');
const analyticsRoutes = require('./routes/analyticsRoutes');
const voiceRoutes = require('./routes/voiceRoutes');
const eventsRoutes = require('./routes/eventsRoutes');
const upvoteRoutes = require('./routes/upvoteRoutes');
const ratingRoutes = require('./routes/ratingRoutes');
const moderationRoutes = require('./routes/moderationRoutes');
const webhookRoutes = require('./routes/webhookRoutes');

app.use('/api/auth', authRoutes);
app.use('/api/complaints', complaintRoutes);
app.use('/api/emergencies', emergencyRoutes);
app.use('/api/analytics', analyticsRoutes);
app.use('/api/complaints/voice', voiceRoutes);
app.use('/api/events', eventsRoutes);
app.use('/api/upvotes', upvoteRoutes);
app.use('/api/ratings', ratingRoutes);
app.use('/api/moderation', moderationRoutes);
app.use('/api/webhooks', webhookRoutes);

// Health check
app.get('/health', (req, res) => {
  if (mongoose.connection.readyState !== 1) res.status(503);
  res.json({
    status: mongoose.connection.readyState === 1 ? 'healthy' : 'unavailable',
    visionTrial: require('./services/visionTrial').status(),
    visionMode: require('./services/visionTrial').trial ? (process.env.CIVIC_LOCAL_MODE==='research'?'research':'run') : 'manual',
    version: 'Gen-6.0',
    security: 'Hardened (Phase B)',
    features: [
      'Trust Scoring', 'Risk Assessment', 'SLA Management',
      'Duplicate Detection', 'Emergency System', 'Analytics & Heatmaps',
      'Voice-to-Complaint', 'Real-time SOS Alerts',
      'Helmet HTTP Security Headers', 'Hardened CORS Allowlist',
      'MongoDB Injection Sanitizer', 'Rate Limiting',
      'DTO Validation (Joi)', 'Idempotency Key Dedup',
      // Phase B additions:
      'Resolution Evidence Verification (GPS + Timestamp + AI)',
      '14-Day Dispute Window',
      'Bot Upvote Anomaly Detection',
      'MFA Mandatory for Authority Roles',
      'Webhook System (HMAC-SHA256 + Replay Protection)',
      'FCM Push + SMS Notifications',
      'My-Penalties Endpoint',
      'Dual-Admin Permanent Ban Approval',
      'Appeal Routing to Different Admin'
    ]
  });
});

// Root Route (Welcome Message)
app.get('/', (req, res) => {
  res.json({
    success: true,
    message: 'Welcome to CIVI Lens API',
    version: 'Gen-5',
    endpoints: {
      health: '/health',
      docs: '/api-docs (coming soon)'
    }
  });
});

// Socket.IO for real-time updates
io.on('connection', (socket) => {
  console.log('👤 User connected:', socket.id);

  // Subscribe to general complaints updates
  socket.on('subscribe_complaints', () => {
    socket.join('complaints');
    console.log('📡 Subscribed to complaints updates');
  });

  socket.on('subscribe_public_emergencies', () => socket.join('public_emergencies'));
  // Subscribe to emergency alerts (Admin only)
  socket.on('subscribe_emergency_alerts', token => {
    staffAction(token, () => {
      socket.staffToken=token;
      socket.join('emergency_alerts');
    });

  });

  // Only the HTTP status endpoint may issue codes. The receipt has its own JWT audience.
  let watchTimer, watchedId, lastExpiry;
  const stopWatch = () => {
    clearInterval(watchTimer);
    if (watchedId) socket.leave('reporter:' + watchedId);
    watchedId = null;
  };
  socket.on('disconnect', stopWatch);
  socket.on('watch_sos', async receipt => {
    try {
      const {sos,exp} = require('jsonwebtoken').verify(receipt, process.env.JWT_SECRET, {audience:'sos-receipt'});
      if (!/^[a-f0-9]{24}$/.test(sos) || watchedId===sos) return;
      stopWatch();
      watchedId=sos;
      lastExpiry=null;
      await socket.join('reporter:' + sos);
      // Poll only active receipt holders, so an update on another worker is recovered.
      let busy=false;
      const refresh=async () => {
        if (busy || watchedId!==sos) return;
        if (!socket.connected || Date.now()>=exp*1000) return stopWatch();
        busy=true;
        try {
          const row=await require('./models/EmergencyComplaint').findById(sos)
              .select('verificationCode status codeExpiresAt codeAttempts').lean();
          if (watchedId!==sos) return;
          if (!row || row.status==='resolved') {
            if (row) socket.emit('EMERGENCY_RESOLVED',{emergencyId:sos});
            return stopWatch();
          }
          if (lastExpiry && (!row.verificationCode || !(row.codeExpiresAt>new Date()) || row.codeAttempts>=5)) {
            lastExpiry=null;
            socket.emit('SOS_CODE_EXPIRED',{emergencyId:sos});
          }
          if (row.verificationCode && row.codeExpiresAt>new Date() && row.codeAttempts<5 &&
              lastExpiry!==+row.codeExpiresAt) {
            const code=require('./services/emergencyCode').open(row._id,row.verificationCode);
            if (!code) return;
            lastExpiry=+row.codeExpiresAt;
            socket.emit('EMERGENCY_ACKNOWLEDGED',{emergencyId:sos,expiresAt:row.codeExpiresAt,
                verificationCode:code,timestamp:new Date()});
          }
        } catch { /* Retry transient database failures at the next interval. */ }
        finally {busy=false;}
      };
      watchTimer=setInterval(refresh,3000);
      watchTimer.unref();
      await refresh();
    } catch { /* Invalid receipt. */ }
  });

  // Revalidate privileged events, including account approval, on every action.
  const staffAction = (token, action) => {
    if (typeof token !== 'string') return;
    const request = {headers:{authorization:'Bearer ' + token}};
    require('./middleware/authMiddleware').optionalAuth(request, null, () => {
      if (['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].includes(request.user?.role)) action();
    });
  };
  socket.on('acknowledge_emergency', (emergencyId, token) => {
    if (typeof emergencyId !== 'string') return;
    staffAction(token, () => require('./services/liveEvents').publish('emergency_acknowledged', {emergencyId}));
  });
  socket.on('START_SOS_TIMER', (data, token) => {
    if (typeof data?.emergencyId !== 'string' || typeof data.status !== 'string') return;
    staffAction(token, () => require('./services/liveEvents').publish('START_SOS_TIMER', {
      emergencyId:data.emergencyId, status:data.status, timestamp:new Date()
    }));
  });
  socket.on('ESCALATE_EMERGENCY', data => {
    if (typeof data?.emergencyId !== 'string' || !socket.rooms.has('reporter:' + data.emergencyId)) return;
    require('./services/liveEvents').publish('EMERGENCY_ESCALATED',{emergencyId:data.emergencyId,timestamp:new Date()});
  });

  socket.on('disconnect', () => {
    console.log('👋 User disconnected:', socket.id);
  });
});

// Emergency namespace for dedicated SOS channel
const emergencyNamespace = io.of('/emergency');
emergencyNamespace.use((socket,next) => {
  const token=socket.handshake.auth?.token;
  const request={headers:{authorization:'Bearer '+(typeof token==='string'?token:'')}};
  require('./middleware/authMiddleware').optionalAuth(request,null,()=>{
    if (['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].includes(request.user?.role)) {
      socket.staffToken=token;
      return next();
    }
    next(new Error('Staff sign-in required'));
  });
});
emergencyNamespace.on('connection', (socket) => {
  console.log('🚨 Emergency channel connected:', socket.id);

  socket.on('disconnect', () => {
    console.log('🚨 Emergency channel disconnected:', socket.id);
  });
});

// Make emergency namespace available globally
global.emergencyNamespace = emergencyNamespace;

// Global Error Handler (Improved)
app.use((err, req, res, next) => {
  if (err.type === 'entity.parse.failed') return res.status(400).json({error:'Invalid JSON'});
  if (err.code === 'LIMIT_FILE_SIZE' || err.type === 'entity.too.large') return res.status(413).json({error:'Payload too large'});
  if (err.name === 'MulterError') return res.status(422).json({error:'Invalid upload'});
  console.error('❌ Unhandled Error:', err.stack);

  // Mongoose validation error
  if (err.name === 'ValidationError') {
    return res.status(400).json({
      success: false,
      error: 'Validation Error',
      details: process.env.NODE_ENV === 'development' ? err.message : 'Invalid input data'
    });
  }

  // Mongoose cast error (invalid ID)
  if (err.name === 'CastError') {
    return res.status(404).json({
      success: false,
      error: 'Resource not found'
    });
  }

  // JWT errors
  if (err.name === 'JsonWebTokenError' || err.name === 'TokenExpiredError') {
    return res.status(401).json({
      success: false,
      error: 'Authentication failed'
    });
  }

  // Default server error
  res.status(err.statusCode || 500).json({
    success: false,
    error: 'Request failed',
    stack: process.env.NODE_ENV === "development" ? err.stack : undefined,
    details: process.env.NODE_ENV === 'development' ? err.message : undefined
  });
});

// 404 Handler
app.use((req, res) => {
  res.status(404).json({
    success: false,
    error: 'Route not found',
    path: req.originalUrl
  });
});

const PORT = process.env.PORT || 5000;
connected.then(() => server.listen(PORT, process.env.HOST || "127.0.0.1", () => {
  console.log(`🚀 Server running on port ${PORT}`);
  console.log(`📊 Gen-5 Features: Trust Scoring, Risk Assessment, SLA Management, Analytics, Voice, Real-time SOS`);
  console.log(`🔗 API: http://localhost:${PORT}/api`);
  console.log(`💚 Health: http://localhost:${PORT}/health`);
  console.log(`🚨 Emergency WebSocket: Ready`);
}));

module.exports = { app, server, io, emergencyNamespace };
