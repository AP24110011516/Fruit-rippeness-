import React, { useState, useEffect, useRef } from 'react';
import axios from 'axios';
import { Camera, Image as ImageIcon, CheckCircle, AlertTriangle, CloudSun } from 'lucide-react';

const FRUITS = ['Banana', 'Mango', 'Apple', 'Orange', 'Pineapple', 'Watermelon', 'Grapes', 'Coconut'];

export default function ImageAnalysis() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [selectedFruit, setSelectedFruit] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  
  const [weather, setWeather] = useState(null);
  const [weatherLoading, setWeatherLoading] = useState(false);

  const cameraInputRef = useRef(null);
  const galleryInputRef = useRef(null);

  // Fetch weather automatically if geolocation is available
  useEffect(() => {
    if ("geolocation" in navigator) {
      setWeatherLoading(true);
      navigator.geolocation.getCurrentPosition(
        async (position) => {
          try {
            const res = await axios.post('http://localhost:8000/weather', {
              latitude: position.coords.latitude,
              longitude: position.coords.longitude
            });
            setWeather(res.data);
          } catch (err) {
            console.error(err);
          } finally {
            setWeatherLoading(false);
          }
        },
        () => setWeatherLoading(false)
      );
    }
  }, []);

  const handleFileSelection = (selectedFile) => {
    setFile(selectedFile);
    setPreview(URL.createObjectURL(selectedFile));
    setResult(null);
    setError('');
  };

  const handleFruitClick = (fruit) => {
    setSelectedFruit(fruit);
    if (cameraInputRef.current) {
      cameraInputRef.current.click();
    }
  };

  const handleAnalyze = async () => {
    if (!file) return;
    
    setLoading(true);
    setResult(null);
    setError('');
    
    const formData = new FormData();
    formData.append('file', file);
    if (selectedFruit) {
      formData.append('fruitType', selectedFruit);
    }
    
    try {
      const response = await axios.post('http://localhost:8000/image-analyze', formData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      });
      
      if (response.data.error) {
        setError(response.data.error);
      } else {
        setResult(response.data);
      }
    } catch (err) {
      setError('Failed to connect to API. Is the backend running?');
    } finally {
      setLoading(false);
    }
  };

  const getStageInfo = (data) => {
    const pct = data.ripeness_percentage || 0;
    const stageStr = data.stage || '';
    
    if (pct > 80) {
      return { stage: 'Overripe', suggestion: "DON'T SELL, THROW OUTSIDE (NOT GOOD FOR HEALTH)", color: 'bg-red-500', bg: 'bg-red-50', text: 'text-red-700' };
    }
    if (stageStr.toLowerCase() === 'overripe' || data.stage_id === 2) {
      return { stage: 'Overripe', suggestion: 'SELL IMMEDIATELY', color: 'bg-red-500', bg: 'bg-red-50', text: 'text-red-700' };
    }
    if (stageStr.toLowerCase() === 'ripe' || data.stage_id === 1) {
      return { stage: 'Ripe', suggestion: 'READY FOR MARKET SELLING', color: 'bg-agri-darkGreen', bg: 'bg-green-50', text: 'text-green-800' };
    }
    if (pct >= 40) {
      return { stage: 'Semi-ripe', suggestion: 'TRANSPORT CAREFULLY', color: 'bg-agri-orangeAccent', bg: 'bg-orange-50', text: 'text-orange-800' };
    }
    return { stage: 'Unripe', suggestion: 'WAIT BEFORE HARVEST', color: 'bg-gray-500', bg: 'bg-gray-100', text: 'text-gray-700' };
  };

  return (
    <div className="max-w-4xl mx-auto px-4 pb-16 pt-8">
      
      {/* Weather Card */}
      <div className="bg-agri-skyBlue/40 border border-blue-100 p-4 rounded-[2rem] flex items-center justify-between mb-8 shadow-sm">
        <div className="flex items-center gap-4 text-blue-900">
          <CloudSun className="w-10 h-10 text-blue-500" />
          <div>
            <h3 className="font-bold">Your Location Weather</h3>
            {weatherLoading ? (
               <p className="text-sm">Fetching...</p>
            ) : weather ? (
               <p className="text-sm font-medium">Temperature: {weather.temp_c}°C | Humidity: {weather.humidity_pct}%</p>
            ) : (
               <p className="text-sm">Weather unavailable</p>
            )}
          </div>
        </div>
        {weather && (
          <div className="text-right">
            <p className="text-xs font-bold text-gray-500 uppercase tracking-wider mb-1">Expected to ripen</p>
            <p className="font-black text-blue-900 text-lg">In progress</p>
          </div>
        )}
      </div>

      {/* Fruit Icon Grid */}
      <div className="mb-8">
        <h2 className="text-lg font-bold text-gray-800 mb-4 px-2">Quick Select Fruit</h2>
        <div className="grid grid-cols-4 md:grid-cols-8 gap-3">
          {FRUITS.map(f => (
            <button 
              key={f}
              onClick={() => handleFruitClick(f)}
              className={`flex flex-col items-center justify-center p-3 rounded-2xl border-2 transition-all ${
                selectedFruit === f 
                  ? 'border-agri-darkGreen bg-agri-softGreen shadow-md' 
                  : 'border-transparent bg-white shadow-sm hover:shadow-md'
              }`}
            >
              <div className="w-10 h-10 bg-gray-50 rounded-full mb-2 flex items-center justify-center text-xl">
                 {f === 'Banana' ? '🍌' : f === 'Mango' ? '🥭' : f === 'Apple' ? '🍎' : 
                  f === 'Orange' ? '🍊' : f === 'Pineapple' ? '🍍' : f === 'Watermelon' ? '🍉' : 
                  f === 'Grapes' ? '🍇' : '🥥'}
              </div>
              <span className="text-[10px] sm:text-xs font-bold text-gray-700 truncate w-full text-center">{f}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-8">
        {/* Upload Card */}
        <div className="bg-white p-6 rounded-[2rem] shadow-sm border border-gray-100 flex flex-col items-center justify-center text-center">
          
          <input 
            type="file" 
            accept="image/*" 
            capture="environment" 
            className="hidden" 
            ref={cameraInputRef} 
            onChange={(e) => e.target.files[0] && handleFileSelection(e.target.files[0])} 
          />
          <input 
            type="file" 
            accept="image/*" 
            className="hidden" 
            ref={galleryInputRef} 
            onChange={(e) => e.target.files[0] && handleFileSelection(e.target.files[0])} 
          />
          
          {preview ? (
            <div className="w-full relative mb-6">
              <img src={preview} alt="Fruit preview" className="w-full h-64 object-cover rounded-3xl shadow-sm" />
              <div className="absolute top-2 right-2 bg-black/50 text-white text-xs px-3 py-1 rounded-full font-medium">
                {selectedFruit || 'Auto-detect'}
              </div>
            </div>
          ) : (
            <div className="w-full h-64 bg-gray-50 border-2 border-dashed border-gray-200 rounded-3xl flex items-center justify-center mb-6">
              <div className="text-gray-400">
                <ImageIcon className="w-12 h-12 mx-auto mb-2 opacity-50" />
                <p className="font-medium">No image selected</p>
              </div>
            </div>
          )}

          <div className="flex gap-3 w-full mb-4">
            <button 
              onClick={() => cameraInputRef.current?.click()}
              className="flex-1 bg-agri-darkGreen text-white py-4 rounded-2xl font-bold flex items-center justify-center gap-2 hover:bg-green-800 transition-colors"
            >
              <Camera className="w-5 h-5" /> Camera
            </button>
            <button 
              onClick={() => galleryInputRef.current?.click()}
              className="flex-1 bg-agri-softGreen text-agri-darkGreen py-4 rounded-2xl font-bold flex items-center justify-center gap-2 hover:bg-[#cbeacb] transition-colors"
            >
              <ImageIcon className="w-5 h-5" /> Gallery
            </button>
          </div>

          <button 
            onClick={handleAnalyze} 
            disabled={!file || loading} 
            className={`w-full py-4 rounded-2xl font-bold text-lg transition-all ${
              !file || loading
                ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                : 'bg-agri-orangeAccent text-white shadow-lg hover:shadow-xl hover:bg-orange-600'
            }`}
          >
            {loading ? 'Analyzing AI Model...' : 'Predict Ripeness'}
          </button>
        </div>

        {/* Output Card */}
        <div className="flex flex-col">
          {error && (
             <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-2xl flex items-start mb-4">
               <AlertTriangle className="w-5 h-5 mr-3 mt-0.5 flex-shrink-0" />
               <p className="font-medium text-sm">{error}</p>
             </div>
          )}
          
          {result && !error ? (() => {
            const info = getStageInfo(result);
            return (
              <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-gray-100 flex-1 animate-[fadeIn_0.4s_ease-out]">
                <h3 className="text-xl font-bold text-gray-800 mb-6 flex items-center">
                  <CheckCircle className="w-6 h-6 text-agri-darkGreen mr-2" /> Prediction Result
                </h3>
                
                <div className="space-y-6">
                  <div className="flex justify-between items-center pb-4 border-b border-gray-100">
                    <span className="text-gray-500 font-medium tracking-wide">Fruit detected</span>
                    <span className="font-bold text-lg capitalize">{result.fruit || selectedFruit || 'Unknown'}</span>
                  </div>
                  
                  <div>
                    <div className="flex justify-between items-end mb-2">
                      <span className="text-gray-500 font-medium tracking-wide">Ripeness</span>
                      <span className="font-black text-3xl text-gray-800">{result.ripeness_percentage}%</span>
                    </div>
                    {/* Progress Bar */}
                    <div className="w-full bg-gray-100 rounded-full h-4 overflow-hidden flex">
                       <div 
                         className={`h-full ${info.color} rounded-r-full transition-all duration-1000 ease-out`} 
                         style={{ width: `${result.ripeness_percentage}%` }}
                       ></div>
                    </div>
                  </div>

                  <div className="flex gap-4">
                    <div className="flex-1 bg-gray-50 p-4 rounded-2xl border border-gray-100">
                      <span className="block text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">Stage</span>
                      <span className={`inline-block px-3 py-1 rounded-lg text-sm font-bold ${info.bg} ${info.text}`}>
                        {info.stage}
                      </span>
                    </div>
                    
                    <div className="flex-1 bg-gray-50 p-4 rounded-2xl border border-gray-100">
                      <span className="block text-xs font-bold text-gray-400 uppercase tracking-widest mb-1">Confidence</span>
                      <span className="text-lg font-bold text-gray-800">
                        {(result.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                  </div>
                  
                  <div className={`${info.bg} ${info.text} p-5 rounded-2xl border border-white/50 text-center shadow-inner`}>
                    <p className="text-xs font-bold uppercase tracking-widest mb-2 opacity-80">Farmer Suggestion</p>
                    <p className="text-lg font-black leading-tight">{info.suggestion}</p>
                  </div>
                </div>
              </div>
            );
          })() : !error && (
            <div className="h-full flex flex-col items-center justify-center p-8 text-center bg-gray-50/50 rounded-[2rem] border-2 border-dashed border-gray-200">
               <Camera className="w-16 h-16 text-gray-300 mb-4" />
               <p className="text-gray-400 font-medium max-w-xs">Upload an image to see the AI prediction result card here.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
