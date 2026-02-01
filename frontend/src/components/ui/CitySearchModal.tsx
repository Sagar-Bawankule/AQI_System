"use client";

import { useState, useEffect, useCallback } from "react";
import { dataApi, CitySearchResult, SearchAQIResponse, getAQIColor, getAQIBucket } from "@/lib/api";

interface CitySearchModalProps {
    isOpen: boolean;
    onClose: () => void;
}

export function CitySearchModal({ isOpen, onClose }: CitySearchModalProps) {
    const [searchQuery, setSearchQuery] = useState("");
    const [searchResults, setSearchResults] = useState<CitySearchResult[]>([]);
    const [selectedCity, setSelectedCity] = useState<SearchAQIResponse | null>(null);
    const [loading, setLoading] = useState(false);
    const [loadingAQI, setLoadingAQI] = useState(false);
    const [error, setError] = useState("");

    // Debounced search
    useEffect(() => {
        if (searchQuery.length < 2) {
            setSearchResults([]);
            return;
        }

        const timer = setTimeout(async () => {
            setLoading(true);
            setError("");
            try {
                const response = await dataApi.searchCities(searchQuery);
                setSearchResults(response.data.cities || []);
            } catch (err) {
                console.error("Search error:", err);
                setError("Failed to search cities. Please try again.");
            } finally {
                setLoading(false);
            }
        }, 300);

        return () => clearTimeout(timer);
    }, [searchQuery]);

    const handleSelectCity = async (city: CitySearchResult) => {
        setLoadingAQI(true);
        setError("");
        try {
            const response = await dataApi.searchAndGetAQI(city.name);
            setSelectedCity(response.data);
            setSearchResults([]);
            setSearchQuery("");
        } catch (err: any) {
            console.error("AQI fetch error:", err);
            setError(err.response?.data?.detail || "Failed to fetch AQI for this city.");
        } finally {
            setLoadingAQI(false);
        }
    };

    const handleClose = useCallback(() => {
        setSearchQuery("");
        setSearchResults([]);
        setSelectedCity(null);
        setError("");
        onClose();
    }, [onClose]);

    // Close on Escape key
    useEffect(() => {
        const handleEscape = (e: KeyboardEvent) => {
            if (e.key === "Escape") handleClose();
        };
        window.addEventListener("keydown", handleEscape);
        return () => window.removeEventListener("keydown", handleEscape);
    }, [handleClose]);

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
            {/* Backdrop */}
            <div
                className="absolute inset-0 bg-black/60 backdrop-blur-sm"
                onClick={handleClose}
            />

            {/* Modal */}
            <div className="relative w-full max-w-lg bg-card rounded-2xl shadow-xl border border-border animate-fade-in">
                {/* Header */}
                <div className="flex items-center justify-between p-4 border-b border-border">
                    <div>
                        <h2 className="text-xl font-bold">Search Any City</h2>
                        <p className="text-sm text-muted-foreground">
                            Find AQI for any city in India
                        </p>
                    </div>
                    <button
                        onClick={handleClose}
                        className="p-2 rounded-lg hover:bg-muted transition-colors"
                    >
                        <svg className="h-5 w-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>

                {/* Search Input */}
                <div className="p-4">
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
                            placeholder="Type city name... (e.g., Varanasi, Agra, Surat)"
                            value={searchQuery}
                            onChange={(e) => setSearchQuery(e.target.value)}
                            className="w-full pl-10 pr-4 py-3 rounded-xl bg-muted border border-border focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent transition-all text-lg"
                            autoFocus
                        />
                        {loading && (
                            <div className="absolute right-3 top-1/2 -translate-y-1/2">
                                <svg className="animate-spin h-5 w-5 text-primary" fill="none" viewBox="0 0 24 24">
                                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                                </svg>
                            </div>
                        )}
                    </div>
                </div>

                {/* Error Message */}
                {error && (
                    <div className="mx-4 mb-4 p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-500 text-sm">
                        {error}
                    </div>
                )}

                {/* Search Results */}
                {searchResults.length > 0 && !selectedCity && (
                    <div className="px-4 pb-4 max-h-64 overflow-y-auto">
                        <p className="text-sm text-muted-foreground mb-2">
                            Select a city to view its AQI:
                        </p>
                        <div className="space-y-2">
                            {searchResults.map((city, index) => (
                                <button
                                    key={`${city.name}-${index}`}
                                    onClick={() => handleSelectCity(city)}
                                    disabled={loadingAQI}
                                    className="w-full p-3 rounded-xl bg-muted/50 hover:bg-muted border border-border hover:border-primary/50 transition-all text-left flex items-center justify-between group disabled:opacity-50"
                                >
                                    <div>
                                        <p className="font-medium group-hover:text-primary transition-colors">
                                            {city.name}
                                        </p>
                                        <p className="text-sm text-muted-foreground">
                                            {city.state && `${city.state}, `}{city.country}
                                        </p>
                                    </div>
                                    <svg className="h-5 w-5 text-muted-foreground group-hover:text-primary transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                                    </svg>
                                </button>
                            ))}
                        </div>
                    </div>
                )}

                {/* Loading AQI */}
                {loadingAQI && (
                    <div className="px-4 pb-4 text-center py-8">
                        <svg className="animate-spin h-8 w-8 text-primary mx-auto mb-3" fill="none" viewBox="0 0 24 24">
                            <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                            <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                        </svg>
                        <p className="text-muted-foreground">Fetching AQI data...</p>
                    </div>
                )}

                {/* AQI Result */}
                {selectedCity && !loadingAQI && (
                    <div className="px-4 pb-4">
                        <div className="p-4 rounded-xl bg-gradient-to-r from-primary/10 to-purple-500/10 border border-primary/20">
                            <div className="flex items-center justify-between mb-4">
                                <div>
                                    <h3 className="text-2xl font-bold">{selectedCity.city}</h3>
                                    <p className="text-sm text-muted-foreground">Real-time Air Quality</p>
                                </div>
                                <div
                                    className="text-4xl font-bold"
                                    style={{ color: getAQIColor(selectedCity.aqi) }}
                                >
                                    {selectedCity.aqi}
                                </div>
                            </div>

                            <div className="flex items-center gap-2 mb-4">
                                <span
                                    className="px-3 py-1 rounded-full text-sm font-medium"
                                    style={{
                                        backgroundColor: `${getAQIColor(selectedCity.aqi)}20`,
                                        color: getAQIColor(selectedCity.aqi)
                                    }}
                                >
                                    {selectedCity.bucket}
                                </span>
                                <span className="text-sm text-muted-foreground">
                                    Updated: {new Date(selectedCity.timestamp).toLocaleTimeString()}
                                </span>
                            </div>

                            {/* Pollutants Grid */}
                            <div className="grid grid-cols-3 gap-3">
                                <div className="p-2 rounded-lg bg-card/50">
                                    <p className="text-xs text-muted-foreground">PM2.5</p>
                                    <p className="font-semibold">{selectedCity.pm2_5} µg/m³</p>
                                </div>
                                <div className="p-2 rounded-lg bg-card/50">
                                    <p className="text-xs text-muted-foreground">PM10</p>
                                    <p className="font-semibold">{selectedCity.pm10} µg/m³</p>
                                </div>
                                <div className="p-2 rounded-lg bg-card/50">
                                    <p className="text-xs text-muted-foreground">NO₂</p>
                                    <p className="font-semibold">{selectedCity.no2} µg/m³</p>
                                </div>
                                <div className="p-2 rounded-lg bg-card/50">
                                    <p className="text-xs text-muted-foreground">SO₂</p>
                                    <p className="font-semibold">{selectedCity.so2} µg/m³</p>
                                </div>
                                <div className="p-2 rounded-lg bg-card/50">
                                    <p className="text-xs text-muted-foreground">O₃</p>
                                    <p className="font-semibold">{selectedCity.o3} µg/m³</p>
                                </div>
                                <div className="p-2 rounded-lg bg-card/50">
                                    <p className="text-xs text-muted-foreground">CO</p>
                                    <p className="font-semibold">{selectedCity.co} µg/m³</p>
                                </div>
                            </div>
                        </div>

                        {/* Search Again Button */}
                        <button
                            onClick={() => {
                                setSelectedCity(null);
                                setSearchQuery("");
                            }}
                            className="w-full mt-4 py-3 rounded-xl bg-muted hover:bg-muted/80 font-medium transition-colors"
                        >
                            Search Another City
                        </button>
                    </div>
                )}

                {/* Initial State / Help Text */}
                {searchQuery.length < 2 && !selectedCity && !searchResults.length && (
                    <div className="px-4 pb-6 text-center">
                        <div className="p-6 rounded-xl bg-muted/30">
                            <svg className="h-12 w-12 mx-auto text-muted-foreground mb-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                            </svg>
                            <p className="text-muted-foreground">
                                Start typing to search for any city in India
                            </p>
                            <p className="text-sm text-muted-foreground mt-2">
                                Examples: Varanasi, Agra, Surat, Indore, Patna, Ranchi...
                            </p>
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}
