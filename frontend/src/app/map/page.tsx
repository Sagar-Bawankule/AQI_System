"use client";

import { useState, useEffect, useCallback } from "react";
import { Card } from "@/components/ui/Card";
import { dataApi, getAQIColor, getAQIBucket, LiveCityAQI, SearchAQIResponse } from "@/lib/api";
import dynamic from "next/dynamic";

// Dynamically import the map component to avoid SSR issues with Leaflet
const MapContainer = dynamic(
    () => import("./MapContainer"),
    {
        ssr: false,
        loading: () => (
            <div className="h-[500px] bg-muted/50 rounded-xl flex items-center justify-center">
                <div className="text-center">
                    <svg className="animate-spin h-8 w-8 text-primary mx-auto mb-3" fill="none" viewBox="0 0 24 24">
                        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                    </svg>
                    <p className="text-muted-foreground">Loading map...</p>
                </div>
            </div>
        )
    }
);

interface CityMarker {
    name: string;
    lat: number;
    lng: number;
    aqi: number;
    bucket: string;
    pm2_5?: number;
    pm10?: number;
}

export default function MapPage() {
    const [cities, setCities] = useState<CityMarker[]>([]);
    const [selectedCity, setSelectedCity] = useState<CityMarker | null>(null);
    const [loading, setLoading] = useState(true);
    const [searchQuery, setSearchQuery] = useState("");
    const [searchResults, setSearchResults] = useState<any[]>([]);
    const [searchLoading, setSearchLoading] = useState(false);
    const [searchedCity, setSearchedCity] = useState<CityMarker | null>(null);

    // Fetch live AQI data
    useEffect(() => {
        const fetchData = async () => {
            try {
                const response = await dataApi.getLiveAQI();
                const data = response.data;

                if (data.data && data.data.length > 0) {
                    const cityMarkers: CityMarker[] = data.data.map((item: LiveCityAQI) => ({
                        name: item.city,
                        lat: item.latitude,
                        lng: item.longitude,
                        aqi: item.aqi,
                        bucket: item.bucket,
                        pm2_5: item.pm2_5,
                        pm10: item.pm10,
                    }));
                    setCities(cityMarkers);
                }
            } catch (error) {
                console.error("Error fetching AQI data:", error);
                // Fallback data
                setCities([
                    { name: "Delhi", lat: 28.6139, lng: 77.209, aqi: 285, bucket: "Poor" },
                    { name: "Mumbai", lat: 19.076, lng: 72.8777, aqi: 124, bucket: "Moderate" },
                    { name: "Bangalore", lat: 12.9716, lng: 77.5946, aqi: 78, bucket: "Satisfactory" },
                    { name: "Chennai", lat: 13.0827, lng: 80.2707, aqi: 95, bucket: "Satisfactory" },
                    { name: "Kolkata", lat: 22.5726, lng: 88.3639, aqi: 156, bucket: "Moderate" },
                    { name: "Hyderabad", lat: 17.385, lng: 78.4867, aqi: 112, bucket: "Moderate" },
                ]);
            } finally {
                setLoading(false);
            }
        };

        fetchData();
    }, []);

    // Search for cities
    useEffect(() => {
        if (searchQuery.length < 2) {
            setSearchResults([]);
            return;
        }

        const timer = setTimeout(async () => {
            setSearchLoading(true);
            try {
                const response = await dataApi.searchCities(searchQuery);
                setSearchResults(response.data.cities || []);
            } catch (error) {
                console.error("Search error:", error);
            } finally {
                setSearchLoading(false);
            }
        }, 300);

        return () => clearTimeout(timer);
    }, [searchQuery]);

    // Handle searching a city and getting its AQI
    const handleSearchCity = async (cityName: string) => {
        setSearchLoading(true);
        setSearchResults([]);
        setSearchQuery("");

        try {
            const response = await dataApi.searchAndGetAQI(cityName);
            const data = response.data;

            const newCity: CityMarker = {
                name: data.city,
                lat: data.latitude,
                lng: data.longitude,
                aqi: data.aqi,
                bucket: data.bucket,
                pm2_5: data.pm2_5,
                pm10: data.pm10,
            };

            setSearchedCity(newCity);
            setSelectedCity(newCity);

            // Add to cities list if not already present
            if (!cities.find(c => c.name === newCity.name)) {
                setCities(prev => [...prev, newCity]);
            }
        } catch (error) {
            console.error("Error fetching city AQI:", error);
        } finally {
            setSearchLoading(false);
        }
    };

    const handleCitySelect = useCallback((city: CityMarker) => {
        setSelectedCity(city);
        setSearchedCity(null);
    }, []);

    return (
        <div className="container mx-auto px-4 py-8">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-4xl font-bold mb-2">
                    <span className="bg-gradient-to-r from-primary to-purple-500 bg-clip-text text-transparent">
                        Interactive AQI Map
                    </span>
                </h1>
                <p className="text-muted-foreground text-lg">
                    Explore real-time air quality across India with live data
                </p>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                {/* Map Container */}
                <div className="lg:col-span-3">
                    <Card className="p-0 overflow-hidden relative">
                        {/* Search Bar on Map */}
                        <div className="absolute top-4 left-4 right-4 z-[1000] lg:right-auto lg:w-80">
                            <div className="relative">
                                <svg
                                    className="absolute left-3 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground"
                                    fill="none"
                                    stroke="currentColor"
                                    viewBox="0 0 24 24"
                                >
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                                </svg>
                                <input
                                    type="text"
                                    placeholder="Search any city in India..."
                                    value={searchQuery}
                                    onChange={(e) => setSearchQuery(e.target.value)}
                                    className="w-full pl-10 pr-4 py-3 rounded-xl bg-card/95 backdrop-blur-sm border border-border shadow-lg focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent"
                                />
                                {searchLoading && (
                                    <div className="absolute right-3 top-1/2 -translate-y-1/2">
                                        <svg className="animate-spin h-5 w-5 text-primary" fill="none" viewBox="0 0 24 24">
                                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                                        </svg>
                                    </div>
                                )}
                            </div>

                            {/* Search Results Dropdown */}
                            {searchResults.length > 0 && (
                                <div className="mt-2 bg-card/95 backdrop-blur-sm rounded-xl border border-border shadow-xl max-h-64 overflow-y-auto">
                                    {searchResults.map((city, index) => (
                                        <button
                                            key={`${city.name}-${index}`}
                                            onClick={() => handleSearchCity(city.name)}
                                            className="w-full p-3 text-left hover:bg-muted transition-colors border-b border-border last:border-b-0 flex items-center justify-between"
                                        >
                                            <div>
                                                <p className="font-medium">{city.name}</p>
                                                <p className="text-sm text-muted-foreground">
                                                    {city.state && `${city.state}, `}India
                                                </p>
                                            </div>
                                            <svg className="h-4 w-4 text-muted-foreground" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                                            </svg>
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>

                        <MapContainer
                            cities={cities}
                            selectedCity={selectedCity}
                            searchedCity={searchedCity}
                            onCitySelect={handleCitySelect}
                        />
                    </Card>

                    {/* Legend */}
                    <div className="mt-4 flex flex-wrap gap-3 justify-center">
                        {[
                            { label: "Good (0-50)", color: "#00e400" },
                            { label: "Satisfactory (51-100)", color: "#92d050" },
                            { label: "Moderate (101-200)", color: "#ffff00" },
                            { label: "Poor (201-300)", color: "#ff7e00" },
                            { label: "Very Poor (301-400)", color: "#ff0000" },
                            { label: "Severe (401+)", color: "#8b0000" },
                        ].map((item) => (
                            <div key={item.label} className="flex items-center gap-2 px-3 py-1 rounded-full bg-muted/50 border border-border">
                                <div
                                    className="w-4 h-4 rounded-full"
                                    style={{ backgroundColor: item.color }}
                                />
                                <span className="text-sm text-muted-foreground">{item.label}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Side Panel */}
                <div className="space-y-4">
                    {/* Selected City Info */}
                    {selectedCity ? (
                        <Card className="bg-gradient-to-br from-primary/10 to-purple-500/10 border-primary/20">
                            <div className="flex items-center justify-between mb-4">
                                <h2 className="text-xl font-bold">{selectedCity.name}</h2>
                                {searchedCity?.name === selectedCity.name && (
                                    <span className="px-2 py-0.5 text-xs rounded-full bg-primary/20 text-primary">
                                        Searched
                                    </span>
                                )}
                            </div>
                            <div className="space-y-4">
                                <div>
                                    <p className="text-sm text-muted-foreground">Current AQI</p>
                                    <div className="flex items-center gap-3 mt-1">
                                        <span
                                            className="text-4xl font-bold"
                                            style={{ color: getAQIColor(selectedCity.aqi) }}
                                        >
                                            {selectedCity.aqi}
                                        </span>
                                        <span
                                            className="px-3 py-1 rounded-full text-sm font-medium"
                                            style={{
                                                backgroundColor: `${getAQIColor(selectedCity.aqi)}20`,
                                                color: getAQIColor(selectedCity.aqi)
                                            }}
                                        >
                                            {selectedCity.bucket}
                                        </span>
                                    </div>
                                </div>

                                {selectedCity.pm2_5 && (
                                    <div className="grid grid-cols-2 gap-3">
                                        <div className="p-3 rounded-lg bg-card/50 border border-border">
                                            <p className="text-xs text-muted-foreground">PM2.5</p>
                                            <p className="text-lg font-semibold">{selectedCity.pm2_5} µg/m³</p>
                                        </div>
                                        <div className="p-3 rounded-lg bg-card/50 border border-border">
                                            <p className="text-xs text-muted-foreground">PM10</p>
                                            <p className="text-lg font-semibold">{selectedCity.pm10} µg/m³</p>
                                        </div>
                                    </div>
                                )}

                                <div>
                                    <p className="text-sm text-muted-foreground">Coordinates</p>
                                    <p className="font-mono text-sm mt-1">
                                        {selectedCity.lat.toFixed(4)}°N, {selectedCity.lng.toFixed(4)}°E
                                    </p>
                                </div>
                            </div>
                        </Card>
                    ) : (
                        <Card className="text-center py-8">
                            <svg
                                className="h-12 w-12 mx-auto text-muted-foreground mb-3"
                                fill="none"
                                stroke="currentColor"
                                viewBox="0 0 24 24"
                            >
                                <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z"
                                />
                                <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    strokeWidth={2}
                                    d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"
                                />
                            </svg>
                            <p className="text-muted-foreground">
                                Click a marker or search for a city
                            </p>
                        </Card>
                    )}

                    {/* City List */}
                    <Card>
                        <h3 className="font-semibold mb-3">Major Cities</h3>
                        <div className="space-y-2 max-h-[350px] overflow-y-auto">
                            {loading ? (
                                <div className="space-y-2">
                                    {[1, 2, 3, 4, 5].map((i) => (
                                        <div key={i} className="h-12 rounded-lg bg-muted shimmer" />
                                    ))}
                                </div>
                            ) : (
                                [...cities]
                                    .sort((a, b) => b.aqi - a.aqi)
                                    .map((city) => (
                                        <button
                                            key={city.name}
                                            onClick={() => handleCitySelect(city)}
                                            className={`w-full flex items-center justify-between p-3 rounded-lg transition-all ${selectedCity?.name === city.name
                                                ? "bg-primary/10 border border-primary/30"
                                                : "hover:bg-muted border border-transparent"
                                                }`}
                                        >
                                            <div className="flex items-center gap-2">
                                                <div
                                                    className="w-3 h-3 rounded-full"
                                                    style={{ backgroundColor: getAQIColor(city.aqi) }}
                                                />
                                                <span className="font-medium">{city.name}</span>
                                            </div>
                                            <div className="flex items-center gap-2">
                                                <span
                                                    className="text-sm font-bold"
                                                    style={{ color: getAQIColor(city.aqi) }}
                                                >
                                                    {city.aqi}
                                                </span>
                                                <div
                                                    className="w-16 h-2 rounded-full bg-muted overflow-hidden"
                                                >
                                                    <div
                                                        className="h-full rounded-full transition-all"
                                                        style={{
                                                            width: `${Math.min((city.aqi / 500) * 100, 100)}%`,
                                                            backgroundColor: getAQIColor(city.aqi)
                                                        }}
                                                    />
                                                </div>
                                            </div>
                                        </button>
                                    ))
                            )}
                        </div>
                    </Card>

                    {/* Quick Stats */}
                    <Card className="bg-gradient-to-br from-blue-500/10 to-cyan-500/10 border-blue-500/20">
                        <h3 className="font-semibold mb-3 flex items-center gap-2">
                            <svg className="h-5 w-5 text-blue-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                            </svg>
                            Quick Stats
                        </h3>
                        <div className="space-y-3">
                            <div className="flex justify-between items-center">
                                <span className="text-sm text-muted-foreground">Cities Monitored</span>
                                <span className="font-semibold">{cities.length}</span>
                            </div>
                            <div className="flex justify-between items-center">
                                <span className="text-sm text-muted-foreground">Average AQI</span>
                                <span className="font-semibold">
                                    {cities.length > 0
                                        ? Math.round(cities.reduce((sum, c) => sum + c.aqi, 0) / cities.length)
                                        : 0
                                    }
                                </span>
                            </div>
                            <div className="flex justify-between items-center">
                                <span className="text-sm text-muted-foreground">Poor/Severe</span>
                                <span className="font-semibold text-red-500">
                                    {cities.filter(c => c.aqi > 200).length} cities
                                </span>
                            </div>
                        </div>
                    </Card>
                </div>
            </div>
        </div>
    );
}
