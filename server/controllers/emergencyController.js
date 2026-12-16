const {publish}=require('../services/liveEvents');
const EmergencyComplaint = require('../models/EmergencyComplaint');
const { assessEmergencyRisk } = require('../services/riskAssessmentService');
const { logAction } = require('../services/auditLoggingService');
const fs = require('fs');

/**
 * Create Emergency Complaint
 */
const createEmergencyComplaint = async (req, res) => {
    try {
        const { lat, lng, emergencyType, reportedBy } = req.body;
        let imageUrl = '';

        // Handle Image Upload
        if (req.file) {
            try {
                const imageBuffer=await require('sharp')(req.file.path,{limitInputPixels:35000000})
                    .rotate().resize(1920,1920,{fit:'inside',withoutEnlargement:true})
                    .jpeg({quality:82}).toBuffer();
                imageUrl='data:image/jpeg;base64,'+imageBuffer.toString('base64');
            } catch {
                return res.status(422).json({error:'Invalid image. Retry without a photo.'});
            } finally {
                await fs.promises.unlink(req.file.path).catch(()=>{});
            }
        }

        // Map emergency type to category
        const categoryMap = {
            electrical_hazard: 'electricity',
            flooding: 'water',
            road_collapse: 'road',
            water_contamination: 'water',
            fire: 'other',
            gas_leak: 'other',
            structural_damage: 'road',
            other_emergency: 'other'
        };

        const category = categoryMap[emergencyType] || 'other';

        // Assess emergency risk
        const riskAssessment = await assessEmergencyRisk({
            imageUrl,
            location: { lat, lng },
            emergencyType,
            createdAt: new Date()
        });

        // Find nearby emergency services
        const nearbyServices = process.env.SOS_DEMO === 'true' && process.env.NODE_ENV !== 'production'
            ? await findNearbyEmergencyServices({ lat, lng }) : [];

        // Create emergency complaint
        const emergency = new EmergencyComplaint({
            imageUrl,
            category,
            emergencyType,
            department: getDepartmentForEmergency(emergencyType),
            location: {
                type: 'Point',
                coordinates: [parseFloat(lng), parseFloat(lat)]
            },
            riskAssessment,
            nearbyServices,
            reportedBy: {
                userId: reportedBy?.userId || 'anonymous',
                phone: reportedBy?.phone,
                name: reportedBy?.name,
                isOnSite: true
            },
            slaDuration: riskAssessment.recommendedSLA || 15,
            slaDeadline: new Date(Date.now() + (riskAssessment.recommendedSLA || 15) * 60 * 1000)
        });

        await emergency.save();

        // 🚨 REAL-TIME SOS ALERT - Emit to all connected admins
        if (global.io) {
            const alertPayload = {
                complaintId: emergency._id,
                category: emergency.category,
                emergencyType: emergency.emergencyType,
                riskLevel: riskAssessment.severity,
                location: {
                    lat,
                    lng,
                    coordinates: emergency.location.coordinates
                },
                timestamp: emergency.createdAt,
                slaDeadline: emergency.slaDeadline,
                slaDuration: emergency.slaDuration,
                nearbyServices: nearbyServices.length
            };

            // Emit to main emergency alerts room
            publish('STAFF_ALERT', alertPayload);
            publish('PUBLIC_ALERT', {
                ...alertPayload,location:{coordinates:emergency.location.coordinates.map(v=>Number(v.toFixed(2)))}
            });

            // Emit to dedicated emergency namespace
            if (global.emergencyNamespace) {
                publish('NEW_SOS', alertPayload);
            }

            console.log(`🚨 REAL-TIME ALERT SENT: ${emergency._id} | Severity: ${riskAssessment.severity}`);
        }

        // Socket delivery is not confirmation of external dispatch.
        console.log(`🚨 Emergency created: ${emergency._id} | Severity: ${riskAssessment.severity}`);

        res.status(201).json({
            success: true,
            receipt: require('jsonwebtoken').sign({sos:String(emergency._id)}, process.env.JWT_SECRET,
                { audience:'sos-receipt', expiresIn:'24h' }),
            data: emergency,
            riskAssessment,
            nearbyServices,
            sla: {
                deadline: emergency.slaDeadline,
                duration: emergency.slaDuration
            }
        });

    } catch (error) {
        console.error('Error creating emergency:', error);
        res.status(500).json({ success: false, error: 'Server Error', details: process.env.NODE_ENV === "development" ? error.message : undefined });
    }
};

const getEmergencyComplaints = async (req, res) => {
    try {
        const { status, severity } = req.query;

        const query = {};
        if ([status,severity].some(v=>v!==undefined && typeof v!=='string')) return res.sendStatus(400);
        if (status) query.status = status;
        if (severity) query['riskAssessment.severity'] = severity;

        const staff = ['MUNICIPAL_OPERATOR','MUNICIPAL_ADMIN','STATE_ADMIN'].includes(req.user?.role);
        const fields = staff ? '-verificationCode -codeExpiresAt -codeAttempts' : 'category emergencyType status department createdAt slaDeadline riskAssessment.severity location';
        const emergencies = await EmergencyComplaint.find(query).select(fields).sort({ createdAt: -1 }).lean();
        if (!staff) for (const row of emergencies) {
            if (row.location?.coordinates) row.location.coordinates=row.location.coordinates.map(x=>Number(x.toFixed(2)));
        }

        res.status(200).json({
            success: true,
            count: emergencies.length,
            data: emergencies
        });
    } catch (error) {
        console.error('Error fetching emergencies:', error);
        res.status(500).json({ success: false, error: 'Server Error' });
    }
};

const updateEmergencyStatus = async (req, res) => {
    try {
        const { id } = req.params;
        const { status, respondingAgency, respondingOfficer, verificationCode } = req.body;

        const emergency = await EmergencyComplaint.findById(id);
        if (!emergency) {
            return res.status(404).json({ success: false, error: 'Emergency not found' });
        }

        if (status && !['pending','dispatched','on_site','resolved'].includes(status)) return res.sendStatus(422);
        const oldStatus = emergency.status;

        // Only update status if explicitly provided
        if (status) {
            emergency.status = status;
        }

        if (status === 'dispatched' && !emergency.emergencyResponse.dispatchedAt) {
            emergency.emergencyResponse.dispatchedAt = new Date();
            emergency.emergencyResponse.respondingAgency = respondingAgency;
            emergency.emergencyResponse.respondingOfficer = respondingOfficer;
        }

        if (status === 'on_site' && !emergency.emergencyResponse.onSiteAt) {
            emergency.emergencyResponse.onSiteAt = new Date();
            emergency.calculateResponseTime();
        }

        if (oldStatus === 'resolved' && (emergency.isModified('status') || verificationCode)) {
            return res.status(409).json({error:'Already resolved'});
        }
        if (verificationCode) {
            emergency.codeExpiresAt = new Date(Date.now()+5*60000);
            emergency.codeAttempts = 0;
            emergency.verificationCode = require('../services/emergencyCode').seal(emergency._id,
                String(require('node:crypto').randomInt(1000, 10000)));
        }
        if (status === 'resolved' && emergency.verificationCode) {
            return res.status(409).json({error:'Verify the active code to resolve'});
        }

        if (status === 'resolved') {
            emergency.emergencyResponse.resolvedAt = new Date();
            const resolutionTime = (emergency.emergencyResponse.resolvedAt - emergency.createdAt) / (1000 * 60);
            emergency.emergencyResponse.resolutionTime = Math.round(resolutionTime);
        }

        if (status) {
            emergency.checkSLABreach();
        }

        await emergency.save();

        if (status) {
            console.log(`🚨 Emergency status updated: ${id} -> ${status}`);

            // 📡 BROADCAST STATUS UPDATE to all connected clients (for Track page live updates)
            if (global.io) {
                publish('EMERGENCY_STATUS_UPDATE', {
                    emergencyId: id,
                    status: status,
                    oldStatus: oldStatus,
                    updatedAt: new Date()
                });
                console.log(`📡 Status update broadcasted: ${id} -> ${status}`);
            }
        }

        if (verificationCode && global.io) {
            publish('emergency_acknowledged', {emergencyId:id});
        }
        const result = emergency.toObject();
        delete result.verificationCode;
        delete result.codeAttempts;
        delete result.codeExpiresAt;
        res.status(200).json({success:true, data:result});
    } catch (error) {
        if(error.name==='VersionError') return res.status(409).json({error:'Refresh the emergency status'});
        console.error('Error updating emergency:', error);
        res.status(500).json({ success: false, error: 'Server Error' });
    }
};

const verifyEmergencyOtp = async (req, res) => {
    try {
        const { id } = req.params;
        const { otp } = req.body;

        const emergency = await EmergencyComplaint.findById(id);
        if (!emergency) {
            return res.status(404).json({ success: false, error: 'Emergency not found' });
        }

        const now = new Date();
        const active = {_id:id, status:{$ne:'resolved'}, verificationCode:emergency.verificationCode,
            codeExpiresAt:{$gt:now},codeAttempts:{$lt:5}};
        if (!emergency.verificationCode || !(emergency.codeExpiresAt>now) || !(emergency.codeAttempts<5) ||
            !['string','number'].includes(typeof otp) || String(otp)!==require('../services/emergencyCode').open(emergency._id,emergency.verificationCode)) {
            if (emergency.verificationCode) await EmergencyComplaint.updateOne(active,{$inc:{codeAttempts:1}});
            return res.status(400).json({success:false,error:'Invalid or expired OTP'});
        }
        const update = await EmergencyComplaint.updateOne({
            ...active
        }, {$inc:{__v:1},$set:{status:'resolved','emergencyResponse.resolvedAt':now,
            'emergencyResponse.resolutionTime':Math.round((now-emergency.createdAt)/60000)},
            $unset:{verificationCode:1,codeExpiresAt:1,codeAttempts:1}});
        if (!update.modifiedCount) return res.status(409).json({error:'Code already consumed'});
        console.log(`✅ Emergency RESOLVED via OTP: ${id}`);

        if (global.io) {
            publish('EMERGENCY_STATUS_UPDATE',{emergencyId:id,status:'resolved'});
            publish('EMERGENCY_RESOLVED', {
                emergencyId: id,
                resolvedAt: new Date()
            });
        }

        res.status(200).json({ success: true, message: 'Emergency verified and resolved' });

    } catch (error) {
        console.error('Error verifying OTP:', error);
        res.status(500).json({ success: false, error: 'Server Error' });
    }
};

async function findNearbyEmergencyServices(location) {
    // Generate pseudo-random coordinates within 1-5km of the emergency to simulate real proximity filtering
    const getRandomOffset = (maxMeters) => {
        const offset = (Math.random() * maxMeters) / 111320; // roughly 1 degree = 111.32km
        return Math.random() > 0.5 ? offset : -offset;
    };

    const services = [
        {
            type: 'police',
            name: 'Local Police Station',
            distance: Math.floor(Math.random() * 3000) + 500, // 500m to 3.5km
            contactNumber: '100',
            address: 'Generated Geo-Proximity Address',
            coordinates: [location.lng + getRandomOffset(3500), location.lat + getRandomOffset(3500)]
        },
        {
            type: 'hospital',
            name: 'Regional General Hospital',
            distance: Math.floor(Math.random() * 4000) + 1000,
            contactNumber: '108',
            address: 'Generated Geo-Proximity Address',
            coordinates: [location.lng + getRandomOffset(5000), location.lat + getRandomOffset(5000)]
        },
        {
            type: 'fire',
            name: 'District Fire Brigade',
            distance: Math.floor(Math.random() * 5000) + 1500,
            contactNumber: '101',
            address: 'Generated Geo-Proximity Address',
            coordinates: [location.lng + getRandomOffset(6500), location.lat + getRandomOffset(6500)]
        }
    ];

    // Sort by distance ascending so the nearest is first
    return services.sort((a, b) => a.distance - b.distance);
}

function getDepartmentForEmergency(emergencyType) {
    const map = {
        electrical_hazard: 'Electricity Board - Emergency',
        flooding: 'Water Board - Emergency',
        road_collapse: 'Public Works - Emergency',
        fire: 'Fire Department',
        gas_leak: 'Gas Authority - Emergency',
        water_contamination: 'Water Board - Emergency',
        structural_damage: 'Public Works - Emergency',
        other_emergency: 'Emergency Services'
    };
    return map[emergencyType] || 'Emergency Services';
}

module.exports = {
    createEmergencyComplaint,
    getEmergencyComplaints,
    updateEmergencyStatus,
    verifyEmergencyOtp
};
