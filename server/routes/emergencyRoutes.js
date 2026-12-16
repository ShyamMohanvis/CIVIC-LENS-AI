const express = require('express');
const router = express.Router();
const multer = require('multer');
const upload = multer({
    dest: 'uploads/',
    limits: { fileSize: 10 * 1024 * 1024 },
    fileFilter: (req, file, cb) => {
        if (file.mimetype.startsWith('image/')) return cb(null, true);
        cb(new Error('Only image files are allowed'));
    }
});

const { authenticate, authorize, optionalAuth } = require('../middleware/authMiddleware');
const staff = [authenticate, authorize('MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN')];
const emergencyController = require('../controllers/emergencyController');
const { validate, schemas } = require('../middleware/validate');
const { sosLimiter } = require('../middleware/rateLimiter');

// GET /api/emergencies — List emergencies (admin/operator view)
router.get('/', optionalAuth, emergencyController.getEmergencyComplaints);

// POST /api/emergencies — SOS creation: 2/hour/device, DTO validated
router.post('/',
    sosLimiter,
    upload.single('image'),
    (req,res,next)=>{
        const path=req.file?.path;
        if(path) res.once('close',()=>require('fs').promises.unlink(path).catch(()=>{}));
        next();
    },
    validate(schemas.createEmergency),
    emergencyController.createEmergencyComplaint
);

router.patch('/:id/status', ...staff, emergencyController.updateEmergencyStatus);
router.post('/:id/verify', ...staff, emergencyController.verifyEmergencyOtp);

module.exports = router;
