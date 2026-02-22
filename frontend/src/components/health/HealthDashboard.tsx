"use client";

import { useState, useEffect } from "react";
import Link from "next/link";
import { NotificationService } from "@/services/notificationService";

interface HealthRiskData {
    user: string;
    location: string;
    aqi: number;
    aqi_source: string;
    risk_level: string;
    risk_score: number;
    recommendations: string[];
    alert_message: string | null;
    should_notify: boolean;
    health_profile: {
        age: number | null;
        conditions: string[];
        is_smoker: boolean;
    };
}

export default function HealthDashboard() {
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [healthData, setHealthData] = useState<HealthRiskData | null>(null);
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [notificationPermission, setNotificationPermission] = useState<string>("default");

    useEffect(() => {
        const token = localStorage.getItem("token");
        setIsAuthenticated(!!token);

        if (!token) {
            setLoading(false);
            return;
        }

        // Request notification permission once
        const requestNotification = async () => {
            if (typeof window !== 'undefined' && "Notification" in window) {
                setNotificationPermission(Notification.permission);
                if (Notification.permission === "default") {
                    const granted = await NotificationService.requestPermission();
                    setNotificationPermission(granted ? "granted" : "denied");
                }
            }
        };
        requestNotification();

        // Fetch health risk
        fetchHealthRisk();

        // Refresh every 15 minutes
        const interval = setInterval(fetchHealthRisk, 15 * 60 * 1000);
        return () => clearInterval(interval);
    }, []);

    const fetchHealthRisk = async () => {
        try {
            const token = localStorage.getItem("token");
            if (!token) return;

            const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

            const response = await fetch(`${API_URL}/api/health/my-risk`, {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            });

            if (!response.ok) {
                if (response.status === 401) {
                    // Token expired
                    localStorage.removeItem("token");
                    localStorage.removeItem("user");
                    setIsAuthenticated(false);
                    return;
                }
                throw new Error("Failed to fetch health data");
            }

            const data: HealthRiskData = await response.json();
            setHealthData(data);

            // Show notification if needed
            if (data.should_notify && data.alert_message) {
                NotificationService.showHealthAlert(
                    data.alert_message,
                    data.aqi,
                    data.risk_level
                );
            }

        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    };

    const getRiskColor = (level: string) => {
        switch (level) {
            case "Low": return "text-green-500 bg-green-500/10 border-green-500/30";
            case "Moderate": return "text-yellow-500 bg-yellow-500/10 border-yellow-500/30";
            case "High": return "text-orange-500 bg-orange-500/10 border-orange-500/30";
            case "Severe": return "text-red-500 bg-red-500/10 border-red-500/30";
            default: return "text-muted-foreground bg-muted border-border";
        }
    };

    const getRiskIcon = (level: string) => {
        switch (level) {
            case "Low": return "✅";
            case "Moderate": return "⚠️";
            case "High": return "🔶";
            case "Severe": return "🚨";
            default: return "ℹ️";
        }
    };

    // Not logged in - show login prompt
    if (!isAuthenticated) {
        return (
            <div className="bg-card border border-border/50 rounded-2xl p-6 shadow-lg">
                <div className="text-center py-8">
                    <div className="text-4xl mb-4">🏥</div>
                    <h3 className="text-xl font-bold mb-2">Personalized Health Alerts</h3>
                    <p className="text-muted-foreground mb-4">
                        Log in to receive personalized AQI health alerts based on your health profile.
                    </p>
                    <div className="flex gap-3 justify-center">
                        <Link href="/login">
                            <button className="px-6 py-2 rounded-lg bg-primary text-primary-foreground font-medium hover:opacity-90 transition-opacity">
                                Login
                            </button>
                        </Link>
                        <Link href="/register">
                            <button className="px-6 py-2 rounded-lg border border-primary text-primary font-medium hover:bg-primary/10 transition-colors">
                                Register
                            </button>
                        </Link>
                    </div>
                </div>
            </div>
        );
    }

    // Loading state
    if (loading) {
        return (
            <div className="bg-card border border-border/50 rounded-2xl p-6 shadow-lg">
                <div className="flex items-center justify-center py-8">
                    <div className="animate-spin h-8 w-8 border-4 border-primary border-t-transparent rounded-full"></div>
                    <span className="ml-3 text-muted-foreground">Analyzing your health risk...</span>
                </div>
            </div>
        );
    }

    // Error state
    if (error) {
        return (
            <div className="bg-card border border-border/50 rounded-2xl p-6 shadow-lg">
                <div className="text-center py-8 text-red-500">
                    <div className="text-3xl mb-2">⚠️</div>
                    <p>{error}</p>
                    <button
                        onClick={() => { setError(""); fetchHealthRisk(); }}
                        className="mt-4 px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm"
                    >
                        Retry
                    </button>
                </div>
            </div>
        );
    }

    if (!healthData) return null;

    return (
        <div className="bg-card border border-border/50 rounded-2xl p-6 shadow-lg">
            {/* Header */}
            <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl font-bold flex items-center gap-2">
                    <span>🏥</span>
                    Your Health Risk Assessment
                </h2>
                <Link href="/profile" className="text-sm text-primary hover:underline">
                    Edit Profile →
                </Link>
            </div>

            {/* Risk Level Card */}
            <div className={`p-4 rounded-xl border-2 ${getRiskColor(healthData.risk_level)} mb-4`}>
                <div className="flex items-center justify-between">
                    <div>
                        <div className="flex items-center gap-2 mb-1">
                            <span className="text-2xl">{getRiskIcon(healthData.risk_level)}</span>
                            <span className="text-2xl font-bold">{healthData.risk_level} Risk</span>
                        </div>
                        <p className="text-sm opacity-80">
                            AQI in {healthData.location}: <strong>{Math.round(healthData.aqi)}</strong>
                        </p>
                    </div>
                    <div className="text-right">
                        <div className="text-3xl font-bold">{healthData.risk_score}</div>
                        <div className="text-xs opacity-70">Risk Score</div>
                    </div>
                </div>
            </div>

            {/* Alert Message */}
            {healthData.alert_message && (
                <div className={`p-3 rounded-lg mb-4 ${healthData.risk_level === "Severe" ? "bg-red-500/20 text-red-400 border border-red-500/30" :
                        "bg-orange-500/20 text-orange-400 border border-orange-500/30"
                    }`}>
                    <p className="font-medium">{healthData.alert_message}</p>
                </div>
            )}

            {/* Recommendations */}
            <div className="space-y-2 mb-4">
                <h3 className="font-semibold text-sm text-muted-foreground">Recommendations for you:</h3>
                {healthData.recommendations.map((rec, index) => (
                    <div key={index} className="text-sm p-2 rounded-lg bg-muted/30">
                        {rec}
                    </div>
                ))}
            </div>

            {/* Health Profile Summary */}
            <div className="pt-4 border-t border-border">
                <h3 className="font-semibold text-sm text-muted-foreground mb-2">Your Health Profile:</h3>
                <div className="flex flex-wrap gap-2">
                    {healthData.health_profile.age && (
                        <span className="px-2 py-1 rounded-full bg-muted text-xs">
                            Age: {healthData.health_profile.age}
                        </span>
                    )}
                    {healthData.health_profile.conditions.filter(c => c !== "None").map(condition => (
                        <span key={condition} className="px-2 py-1 rounded-full bg-primary/20 text-primary text-xs">
                            {condition}
                        </span>
                    ))}
                    {healthData.health_profile.is_smoker && (
                        <span className="px-2 py-1 rounded-full bg-orange-500/20 text-orange-500 text-xs">
                            🚬 Smoker
                        </span>
                    )}
                </div>
            </div>

            {/* Notification Status */}
            {notificationPermission !== "granted" && (
                <div className="mt-4 p-3 rounded-lg bg-blue-500/10 border border-blue-500/30 text-blue-400 text-sm">
                    <p className="flex items-center gap-2">
                        <span>🔔</span>
                        <span>
                            Enable notifications to receive health alerts.
                            <button
                                onClick={async () => {
                                    const granted = await NotificationService.requestPermission();
                                    setNotificationPermission(granted ? "granted" : "denied");
                                }}
                                className="ml-2 underline hover:no-underline"
                            >
                                Enable Now
                            </button>
                        </span>
                    </p>
                </div>
            )}
        </div>
    );
}
