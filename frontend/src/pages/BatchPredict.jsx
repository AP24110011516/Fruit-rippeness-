import React, { useState } from 'react';
import axios from 'axios';
import { Upload, FileSpreadsheet, Activity } from 'lucide-react';

export default function BatchPredict() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
    setResults(null);
    setError('');
  };

  const handleUpload = async () => {
    if (!file) return;
    setLoading(true);
    setError('');
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
      const response = await axios.post('http://localhost:8000/batch-predict', formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      
      if (response.data.error) {
        setError(response.data.error);
      } else {
        setResults(response.data.predictions);
      }
    } catch (err) {
      setError('Upload failed. Ensure backend is running.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto">
      <div className="text-center mb-10">
        <h1 className="text-4xl font-extrabold text-transparent bg-clip-text bg-gradient-to-r from-purple-500 to-pink-600 tracking-tight">
          Batch Operations
        </h1>
        <p className="mt-4 text-lg text-gray-600">
          Upload a CSV file containing bulk environment data to get instant predictions on thousands of rows.
        </p>
      </div>

      <div className="grid md:grid-cols-3 gap-8">
        <div className="md:col-span-1 glass p-8 rounded-2xl shadow-xl flex flex-col justify-center items-center relative overflow-hidden">
          <div className="absolute top-0 right-0 -mr-8 -mt-8 w-32 h-32 rounded-full bg-purple-100 opacity-50"></div>
          
          <FileSpreadsheet className="w-16 h-16 text-purple-500 mb-6 z-10" />
          <h2 className="text-xl font-bold mb-2 z-10">Upload CSV Data</h2>
          <p className="text-sm text-gray-500 text-center mb-6 z-10">
            Must contain columns: fruit_type, temp_c, humidity_pct, storage_method, current_stage.
          </p>
          
          <div className="w-full z-10">
            <input 
              type="file" 
              accept=".csv" 
              onChange={handleFileChange} 
              className="block w-full text-sm text-gray-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-purple-50 file:text-purple-700 hover:file:bg-purple-100 mb-4 cursor-pointer"
            />
            
            <button
              onClick={handleUpload}
              disabled={!file || loading}
              className={`w-full py-3 rounded-xl font-bold transition-all flex items-center justify-center ${
                !file ? 'bg-gray-200 text-gray-400 cursor-not-allowed' : 'bg-purple-600 text-white hover:bg-purple-700 hover:shadow-lg hover:-translate-y-1 transform'
              }`}
            >
              {loading ? <Activity className="animate-spin w-5 h-5 mr-2" /> : <Upload className="w-5 h-5 mr-2" />}
              {loading ? 'Processing...' : 'Process Batch'}
            </button>
          </div>
          
          {error && <p className="mt-4 text-red-500 text-sm">{error}</p>}
        </div>

        <div className="md:col-span-2 glass rounded-2xl shadow-xl p-8 min-h-[400px]">
          {results ? (
            <div>
              <div className="flex justify-between items-center mb-6">
                <h3 className="text-xl font-bold text-gray-800">Results ({results.length} rows)</h3>
                <span className="px-3 py-1 bg-green-100 text-green-700 rounded-full text-sm font-medium">Successfully Processed</span>
              </div>
              
              <div className="overflow-x-auto rounded-xl border border-gray-200 shadow-inner">
                <table className="min-w-full divide-y divide-gray-200">
                  <thead className="bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Fruit</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Storage</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Temp/Hum</th>
                      <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Days to Ripe</th>
                    </tr>
                  </thead>
                  <tbody className="bg-white divide-y divide-gray-200">
                    {results.slice(0, 10).map((row, idx) => (
                      <tr key={idx} className="hover:bg-gray-50">
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900 capitalize">{row.fruit_type}</td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 capitalize">{row.storage_method.replace('_', ' ')}</td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{row.temp_c}°C / {row.humidity_pct}%</td>
                        <td className="px-6 py-4 whitespace-nowrap text-sm font-bold text-purple-600">{row.days_to_ripe} days</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {results.length > 10 && (
                <div className="mt-4 text-center text-sm text-gray-500 pb-2">
                  Showing top 10 rows. Heatmap rendering is available in Analytics.
                </div>
              )}
            </div>
          ) : (
            <div className="h-full flex flex-col items-center justify-center text-center">
              <div className="w-24 h-24 bg-gray-100 rounded-full flex items-center justify-center mb-4">
                <FileSpreadsheet className="w-10 h-10 text-gray-300" />
              </div>
              <h3 className="text-xl font-medium text-gray-800 mb-2">Awaiting Batch Data</h3>
              <p className="text-gray-500 max-w-sm">
                Upload a CSV file containing hundreds or thousands of rows. The backend will process them in under 10 seconds.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
