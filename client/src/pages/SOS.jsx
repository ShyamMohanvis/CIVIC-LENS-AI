import { useState, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { Link } from "react-router-dom";
import { AlertTriangle, Phone, Shield, MapPin, Loader2 } from "lucide-react";
// Navbar removed from imports

export default function SOS() {
    const [location, setLocation] = useState(null);
    const [loading, setLoading] = useState(true);
    useEffect(() => {
        if (!navigator.geolocation) { setLoading(false); return; }
        navigator.geolocation.getCurrentPosition(({coords}) => {
            setLocation({lat:coords.latitude,lng:coords.longitude});
            setLoading(false);
        }, () => setLoading(false), {timeout:10000,maximumAge:0});
    }, []);

    return (
        <div className="page-wrapper bg-red-50">
            <div className="page-container page-section">

                <div className="mb-4">
                    <Button asChild variant="ghost" size="sm">
                        <Link to="/">← Back</Link>
                    </Button>
                </div>

                <div className="flex flex-col items-center space-y-6 text-center">
                    <div className="relative p-6">
                        <div className="absolute inset-0 bg-red-500 rounded-full animate-ping opacity-20"></div>
                        <div className="relative p-4 bg-red-100 rounded-full dark:bg-red-900/50">
                            <AlertTriangle className="w-16 h-16 text-red-600 dark:text-red-500" />
                        </div>
                    </div>

                    <h1 className="text-3xl font-bold text-red-700 dark:text-red-400">EMERGENCY SOS</h1>
                    <p className="max-w-xs text-muted-foreground">
                        The SOS button runs a local simulation without dispatch. The phone links below place real calls.
                    </p>

                    {loading ? (
                        <div className="flex items-center space-x-2 text-red-600">
                            <Loader2 className="w-5 h-5 animate-spin" />
                            <span>Locating you...</span>
                        </div>
                    ) : location ? (
                        <div className="flex items-center space-x-2 text-sm text-green-600">
                            <MapPin className="w-4 h-4" />
                            <span>Location Detected: {location.lat.toFixed(4)}, {location.lng.toFixed(4)}</span>
                        </div>
                    ) : (
                        <div className="text-sm text-red-500">Could not fetch location</div>
                    )}

                    <div className="w-full max-w-sm space-y-4">
                        <Button asChild className="w-full h-16 text-lg bg-red-600 shadow-lg hover:bg-red-700 shadow-red-500/30 animate-pulse">
                            <a href="tel:100">
                                <Phone className="mr-2 w-6 h-6" /> Call Police (100)
                            </a>
                        </Button>
                        <Button asChild className="w-full h-16 text-lg bg-orange-600 shadow-lg hover:bg-orange-700 shadow-orange-500/30">
                            <a href="tel:108">
                                <Shield className="mr-2 w-6 h-6" /> Call Ambulance (108)
                            </a>
                        </Button>
                    </div>


                </div>
            </div>
        </div>
    );
}
