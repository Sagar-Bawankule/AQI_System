"use client";

import { useState } from "react";
import { Card, StatCard } from "@/components/ui/Card";
import { PollutantBarChart, ChartSkeleton } from "@/components/charts/Charts";

const cities = ["Delhi", "Mumbai", "Bangalore", "Chennai", "Kolkata", "Hyderabad"];

// Mock health data
const mockHealthData = {
    risk_level: "Moderate",
    risk_score: 62,
    contributing_factors: [
        "High PM2.5 levels (78 μg/m³)",
        "Elevated NO₂ concentrations",
        "Poor ventilation conditions",
    ],
    recommendations: [
        "Limit prolonged outdoor activities",
        "Use N95 masks when outdoors",
        "Keep windows closed during peak hours",
        "Use air purifiers indoors",
        "Stay hydrated and monitor symptoms",
    ],
};

const pollutantData = [
    { name: "PM2.5", value: 78, limit: 60 },
    { name: "PM10", value: 145, limit: 100 },
    { name: "NO₂", value: 52, limit: 80 },
    { name: "SO₂", value: 28, limit: 80 },
    { name: "CO", value: 1.2, limit: 2 },
    { name: "O₃", value: 85, limit: 100 },
];

export default function HealthPage() {
    const [selectedCity, setSelectedCity] = useState("Delhi");
    const [loading, setLoading] = useState(false);

    const getRiskColor = (level: string) => {
        switch (level.toLowerCase()) {
            case "low":
                return "text-emerald-500";
            case "moderate":
                return "text-amber-500";
            case "high":
                return "text-orange-500";
            case "severe":
                return "text-red-500";
            default:
                return "text-muted-foreground";
        }
    };

    const getRiskBgColor = (level: string) => {
        switch (level.toLowerCase()) {
            case "low":
                return "from-emerald-500/20 to-emerald-500/5";
            case "moderate":
                return "from-amber-500/20 to-amber-500/5";
            case "high":
                return "from-orange-500/20 to-orange-500/5";
            case "severe":
                return "from-red-500/20 to-red-500/5";
            default:
                return "from-muted to-muted";
        }
    };

    return (
        <div className="container mx-auto px-4 py-8">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-4xl font-bold mb-2">
                    <span className="bg-gradient-to-r from-primary to-purple-500 bg-clip-text text-transparent">
                        Health Risk Assessment
                    </span>
                </h1>
                <p className="text-muted-foreground text-lg">
                    AI-powered health risk analysis based on current air quality
                </p>
            </div>

            {/* City Selector */}
            <Card className="mb-6">
                <div className="flex items-center gap-4">
                    <label className="text-sm font-medium">Select City:</label>
                    <select
                        value={selectedCity}
                        onChange={(e) => setSelectedCity(e.target.value)}
                        className="px-4 py-2 rounded-lg bg-muted border border-border focus:outline-none focus:ring-2 focus:ring-primary"
                    >
                        {cities.map((city) => (
                            <option key={city} value={city}>
                                {city}
                            </option>
                        ))}
                    </select>
                </div>
            </Card>

            {/* Risk Overview */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                {/* Risk Score Card */}
                <Card className={`bg-gradient-to-br ${getRiskBgColor(mockHealthData.risk_level)}`}>
                    <div className="text-center">
                        <h2 className="text-lg font-medium text-muted-foreground mb-4">
                            Current Health Risk
                        </h2>
                        <div className="relative inline-flex items-center justify-center">
                            <svg className="w-32 h-32">
                                <circle
                                    cx="64"
                                    cy="64"
                                    r="56"
                                    stroke="currentColor"
                                    strokeWidth="8"
                                    fill="none"
                                    className="text-muted"
                                />
                                <circle
                                    cx="64"
                                    cy="64"
                                    r="56"
                                    stroke="currentColor"
                                    strokeWidth="8"
                                    fill="none"
                                    strokeDasharray={`${(mockHealthData.risk_score / 100) * 352} 352`}
                                    strokeLinecap="round"
                                    transform="rotate(-90 64 64)"
                                    className={getRiskColor(mockHealthData.risk_level)}
                                />
                            </svg>
                            <div className="absolute">
                                <p className={`text-4xl font-bold ${getRiskColor(mockHealthData.risk_level)}`}>
                                    {mockHealthData.risk_score}
                                </p>
                                <p className="text-xs text-muted-foreground">/100</p>
                            </div>
                        </div>
                        <p className={`text-2xl font-bold mt-4 ${getRiskColor(mockHealthData.risk_level)}`}>
                            {mockHealthData.risk_level}
                        </p>
                    </div>
                </Card>

                {/* Contributing Factors */}
                <Card>
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                        <svg className="h-5 w-5 text-amber-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                        </svg>
                        Contributing Factors
                    </h2>
                    <ul className="space-y-3">
                        {mockHealthData.contributing_factors.map((factor, index) => (
                            <li key={index} className="flex items-start gap-3">
                                <div className="mt-1 w-2 h-2 rounded-full bg-amber-500 flex-shrink-0" />
                                <span className="text-sm">{factor}</span>
                            </li>
                        ))}
                    </ul>
                </Card>

                {/* Recommendations */}
                <Card>
                    <h2 className="text-lg font-semibold mb-4 flex items-center gap-2">
                        <svg className="h-5 w-5 text-emerald-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        Recommendations
                    </h2>
                    <ul className="space-y-3">
                        {mockHealthData.recommendations.map((rec, index) => (
                            <li key={index} className="flex items-start gap-3">
                                <div className="mt-1 w-2 h-2 rounded-full bg-emerald-500 flex-shrink-0" />
                                <span className="text-sm">{rec}</span>
                            </li>
                        ))}
                    </ul>
                </Card>
            </div>

            {/* Pollutant Analysis */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
                <Card>
                    <h2 className="text-xl font-semibold mb-4">Pollutant Levels vs Safe Limits</h2>
                    {loading ? (
                        <ChartSkeleton height={300} />
                    ) : (
                        <PollutantBarChart data={pollutantData} height={300} />
                    )}
                </Card>

                <Card>
                    <h2 className="text-xl font-semibold mb-4">Pollutant Breakdown</h2>
                    <div className="space-y-4">
                        {pollutantData.map((p) => {
                            const percentage = (p.value / p.limit) * 100;
                            const isExceeded = percentage > 100;

                            return (
                                <div key={p.name}>
                                    <div className="flex items-center justify-between mb-1">
                                        <span className="font-medium">{p.name}</span>
                                        <span className={`text-sm ${isExceeded ? "text-red-500" : "text-emerald-500"}`}>
                                            {p.value} / {p.limit} {p.name === "CO" ? "mg/m³" : "μg/m³"}
                                        </span>
                                    </div>
                                    <div className="h-2 rounded-full bg-muted overflow-hidden">
                                        <div
                                            className={`h-full rounded-full transition-all ${isExceeded ? "bg-red-500" : percentage > 70 ? "bg-amber-500" : "bg-emerald-500"
                                                }`}
                                            style={{ width: `${Math.min(100, percentage)}%` }}
                                        />
                                    </div>
                                </div>
                            );
                        })}
                    </div>
                </Card>
            </div>

            {/* Vulnerable Groups */}
            <Card>
                <h2 className="text-xl font-semibold mb-4">Vulnerable Groups Advisory</h2>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    {[
                        { group: "Children", icon: "👶", advice: "Avoid outdoor play" },
                        { group: "Elderly", icon: "👴", advice: "Stay indoors" },
                        { group: "Respiratory Issues", icon: "🫁", advice: "Use inhalers proactively" },
                        { group: "Heart Patients", icon: "❤️", advice: "Limit physical exertion" },
                    ].map((item) => (
                        <div
                            key={item.group}
                            className="p-4 rounded-lg bg-muted/50 border border-border"
                        >
                            <div className="text-3xl mb-2">{item.icon}</div>
                            <h3 className="font-semibold">{item.group}</h3>
                            <p className="text-sm text-muted-foreground mt-1">{item.advice}</p>
                        </div>
                    ))}
                </div>
            </Card>
        </div>
    );
}
