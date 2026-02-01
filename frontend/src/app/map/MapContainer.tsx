"use client";

import { useEffect, useRef, useMemo } from "react";
import L from "leaflet";
import "leaflet/dist/leaflet.css";

interface CityMarker {
    name: string;
    lat: number;
    lng: number;
    aqi: number;
    bucket: string;
    pm2_5?: number;
    pm10?: number;
}

interface MapContainerProps {
    cities: CityMarker[];
    selectedCity: CityMarker | null;
    searchedCity: CityMarker | null;
    onCitySelect: (city: CityMarker) => void;
}

const getAQIColor = (aqi: number) => {
    if (aqi <= 50) return "#00e400";
    if (aqi <= 100) return "#92d050";
    if (aqi <= 200) return "#ffff00";
    if (aqi <= 300) return "#ff7e00";
    if (aqi <= 400) return "#ff0000";
    return "#8b0000";
};

const getMarkerSize = (aqi: number) => {
    // Larger markers for higher AQI
    if (aqi > 300) return 20;
    if (aqi > 200) return 18;
    if (aqi > 100) return 16;
    return 14;
};

export default function MapContainer({
    cities,
    selectedCity,
    searchedCity,
    onCitySelect
}: MapContainerProps) {
    const mapRef = useRef<L.Map | null>(null);
    const markersRef = useRef<{ [key: string]: L.CircleMarker }>({});
    const mapContainerRef = useRef<HTMLDivElement>(null);

    // Initialize map
    useEffect(() => {
        if (mapContainerRef.current && !mapRef.current) {
            // Initialize the map centered on India
            mapRef.current = L.map(mapContainerRef.current, {
                center: [22.5, 82], // Center of India
                zoom: 5,
                zoomControl: true,
                scrollWheelZoom: true,
            });

            // Add OpenStreetMap tiles with a dark theme
            L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
                attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
                subdomains: 'abcd',
                maxZoom: 19
            }).addTo(mapRef.current);

            // Add zoom control to top right
            mapRef.current.zoomControl.setPosition('topright');
        }

        return () => {
            if (mapRef.current) {
                mapRef.current.remove();
                mapRef.current = null;
            }
        };
    }, []);

    // Update markers when cities change
    useEffect(() => {
        if (!mapRef.current) return;

        // Clear existing markers
        Object.values(markersRef.current).forEach(marker => marker.remove());
        markersRef.current = {};

        // Add new markers
        cities.forEach(city => {
            if (!city.lat || !city.lng) return;

            const size = getMarkerSize(city.aqi);
            const color = getAQIColor(city.aqi);

            const marker = L.circleMarker([city.lat, city.lng], {
                radius: size,
                fillColor: color,
                color: selectedCity?.name === city.name ? '#ffffff' : color,
                weight: selectedCity?.name === city.name ? 3 : 2,
                opacity: 1,
                fillOpacity: 0.8,
            }).addTo(mapRef.current!);

            // Create popup content
            const popupContent = `
                <div style="min-width: 150px; font-family: system-ui, sans-serif;">
                    <h3 style="font-size: 16px; font-weight: 700; margin: 0 0 8px 0; color: ${color};">
                        ${city.name}
                    </h3>
                    <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 6px;">
                        <span style="font-size: 24px; font-weight: 700; color: ${color};">${city.aqi}</span>
                        <span style="padding: 4px 10px; border-radius: 20px; background: ${color}20; color: ${color}; font-size: 12px; font-weight: 600;">
                            ${city.bucket}
                        </span>
                    </div>
                    ${city.pm2_5 ? `
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 10px; font-size: 12px;">
                            <div style="padding: 6px; background: #f0f0f0; border-radius: 6px;">
                                <div style="color: #666;">PM2.5</div>
                                <div style="font-weight: 600;">${city.pm2_5} µg/m³</div>
                            </div>
                            <div style="padding: 6px; background: #f0f0f0; border-radius: 6px;">
                                <div style="color: #666;">PM10</div>
                                <div style="font-weight: 600;">${city.pm10} µg/m³</div>
                            </div>
                        </div>
                    ` : ''}
                </div>
            `;

            marker.bindPopup(popupContent, {
                className: 'custom-popup',
                closeButton: true,
            });

            // Click handler
            marker.on('click', () => {
                onCitySelect(city);
            });

            // Hover effects
            marker.on('mouseover', () => {
                marker.setStyle({
                    radius: size + 4,
                    weight: 3,
                    color: '#ffffff',
                });
                marker.openPopup();
            });

            marker.on('mouseout', () => {
                if (selectedCity?.name !== city.name) {
                    marker.setStyle({
                        radius: size,
                        weight: 2,
                        color: color,
                    });
                }
            });

            markersRef.current[city.name] = marker;
        });
    }, [cities, selectedCity, onCitySelect]);

    // Pan to selected city
    useEffect(() => {
        if (selectedCity && mapRef.current) {
            mapRef.current.setView([selectedCity.lat, selectedCity.lng], 8, {
                animate: true,
                duration: 0.5,
            });

            // Highlight the selected marker
            Object.entries(markersRef.current).forEach(([name, marker]) => {
                const city = cities.find(c => c.name === name);
                if (!city) return;

                const size = getMarkerSize(city.aqi);
                const color = getAQIColor(city.aqi);

                if (name === selectedCity.name) {
                    marker.setStyle({
                        radius: size + 4,
                        weight: 3,
                        color: '#ffffff',
                    });
                    marker.openPopup();
                } else {
                    marker.setStyle({
                        radius: size,
                        weight: 2,
                        color: color,
                    });
                }
            });
        }
    }, [selectedCity, cities]);

    // Pan and zoom to searched city
    useEffect(() => {
        if (searchedCity && mapRef.current) {
            mapRef.current.setView([searchedCity.lat, searchedCity.lng], 10, {
                animate: true,
                duration: 0.8,
            });
        }
    }, [searchedCity]);

    return (
        <>
            <style jsx global>{`
                .custom-popup .leaflet-popup-content-wrapper {
                    background: rgba(255, 255, 255, 0.95);
                    backdrop-filter: blur(10px);
                    border-radius: 12px;
                    box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
                    border: 1px solid rgba(255, 255, 255, 0.2);
                }
                .custom-popup .leaflet-popup-tip {
                    background: rgba(255, 255, 255, 0.95);
                }
                .custom-popup .leaflet-popup-content {
                    margin: 12px 14px;
                }
                .leaflet-control-zoom a {
                    background: rgba(17, 24, 39, 0.9) !important;
                    color: white !important;
                    border: 1px solid rgba(255, 255, 255, 0.1) !important;
                }
                .leaflet-control-zoom a:hover {
                    background: rgba(99, 102, 241, 0.9) !important;
                }
            `}</style>
            <div
                ref={mapContainerRef}
                className="h-[500px] w-full relative"
                style={{ zIndex: 0 }}
            />
        </>
    );
}
