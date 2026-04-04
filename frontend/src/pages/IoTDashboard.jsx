import React, { useState, useEffect } from 'react';
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { Cpu, WifiHigh, ThermometerSun, Droplets } from 'lucide-react';

// Simulated live IoT data since we don't have a real ESP32 connected
const generateMockData = () => {
  const data = [];
  const now = new Date();
  for (let i = 20; i >= 0; i--) {
    data.push({
      time: new Date(now.getTime() - i * 60000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      temp: 22 + Math.random() * 5,
      humidity: 50 + Math.random() * 20
    });
  }
  return data;
};

export default function IoTDashboard() {
  const [data, setData] = useState(generateMockData());
  const [isConnected, setIsConnected] = useState(true);

  useEffect(() => {
    // Simulate incoming data every 5 seconds
    const interval = setInterval(() => {
      setData(prev => {
        const newData = [...prev.slice(1)];
        newData.push({
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
          temp: 22 + Math.random() * 5,
          humidity: 50 + Math.random() * 20
        });
        return newData;
      });
    }, 5000);

    return () => clearInterval(interval);
  }, []);

  const latestTemp = data[data.length - 1].temp;
  const latestHum = data[data.length - 1].humidity;

  return (
    <div className="max-w-6xl mx-auto">
      <div className="flex justify-between items-end mb-10">
        <div>
          <h1 className="text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-teal-500 to-cyan-600 tracking-tight">
            IoT Sensor Dashboard
          </h1>
          <p className="mt-4 text-lg text-gray-600">
            Live telemetry data from ESP32 storage room nodes.
          </p>
        </div>
        <div className={`px-4 py-2 rounded-full border flex items-center gap-2 font-medium ${isConnected ? 'bg-emerald-50 text-emerald-700 border-emerald-200' : 'bg-red-50 text-red-700 border-red-200'}`}>
          {isConnected ? <WifiHigh className="w-5 h-5 animate-pulse" /> : <WifiHigh className="w-5 h-5" />}
          {isConnected ? 'ESP32_001 Online' : 'Offline'}
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-6 mb-8">
        <div className="glass p-6 rounded-2xl shadow-sm border-l-4 border-teal-500">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-500 font-medium mb-1">Current Temp</p>
              <h3 className="text-3xl font-black text-gray-800">{latestTemp.toFixed(1)}°C</h3>
            </div>
            <div className="p-3 bg-red-100 rounded-xl"><ThermometerSun className="w-6 h-6 text-red-600" /></div>
          </div>
        </div>
        
        <div className="glass p-6 rounded-2xl shadow-sm border-l-4 border-cyan-500">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-500 font-medium mb-1">Current Humidity</p>
              <h3 className="text-3xl font-black text-gray-800">{latestHum.toFixed(1)}%</h3>
            </div>
            <div className="p-3 bg-blue-100 rounded-xl"><Droplets className="w-6 h-6 text-blue-600" /></div>
          </div>
        </div>

        <div className="glass p-6 rounded-2xl shadow-sm border-l-4 border-gray-800">
          <div className="flex justify-between items-start">
            <div>
              <p className="text-gray-500 font-medium mb-1">Active Nodes</p>
              <h3 className="text-3xl font-black text-gray-800">1</h3>
            </div>
            <div className="p-3 bg-gray-200 rounded-xl"><Cpu className="w-6 h-6 text-gray-700" /></div>
          </div>
        </div>
      </div>

      <div className="glass p-8 rounded-2xl shadow-xl">
        <h3 className="text-xl font-bold text-gray-800 mb-6">Real-time Telemetry</h3>
        <div className="h-[400px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="colorTemp" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="colorHum" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.3}/>
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <cartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E5E7EB" />
              <XAxis dataKey="time" stroke="#9CA3AF" tick={{fontSize: 12}} />
              <YAxis stroke="#9CA3AF" tick={{fontSize: 12}} />
              <Tooltip 
                contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgba(0, 0, 0, 0.1)' }}
              />
              <Area type="monotone" dataKey="temp" stroke="#ef4444" strokeWidth={3} fillOpacity={1} fill="url(#colorTemp)" />
              <Area type="monotone" dataKey="humidity" stroke="#3b82f6" strokeWidth={3} fillOpacity={1} fill="url(#colorHum)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
