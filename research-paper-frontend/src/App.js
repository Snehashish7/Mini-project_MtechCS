import React, { useState } from 'react';
import { Upload, FileText, Users, Mail, Loader2, AlertCircle, CheckCircle } from 'lucide-react';

export default function ResearchPaperAnalyzer() {
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);
  const [stage, setStage] = useState('idle');

  const handleFileChange = (e) => {
    const selectedFile = e.target.files[0];
    if (selectedFile) {
      // Check file type
      const validTypes = ['application/pdf', 'text/plain', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'];
      if (!validTypes.includes(selectedFile.type) && !selectedFile.name.endsWith('.txt') && !selectedFile.name.endsWith('.pdf')) {
        setError('Please upload a PDF, TXT, or DOCX file');
        return;
      }
      setFile(selectedFile);
      setError(null);
      setResults(null);
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a file first');
      return;
    }

    setLoading(true);
    setError(null);
    setStage('uploading');

    const formData = new FormData();
    formData.append('file', file);

    try {
      // Update stage messages during processing
      setTimeout(() => setStage('analyzing'), 1000);
      setTimeout(() => setStage('researching'), 3000);
      setTimeout(() => setStage('finding-contacts'), 5000);

      const response = await fetch('http://localhost:5000/api/analyze-paper', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Failed to analyze paper');
      }

      const data = await response.json();
      setResults(data);
      setStage('complete');
      
      // Log summary
      console.log('✅ Analysis complete:', {
        field: data.field,
        scientists: data.scientists?.length || 0,
        contacts_found: data.summary?.contacts_found || 0
      });
      
      // Show warning if no contacts found
      if (data.summary?.contacts_found === 0) {
        console.warn('⚠️ No email addresses were found automatically. Manual search may be needed.');
      }
    } catch (err) {
      setError(err.message || 'An error occurred while analyzing the paper');
      setStage('idle');
      console.error('Analysis error:', err);
    } finally {
      setLoading(false);
    }
  };

  const getStageMessage = () => {
    const stages = {
      uploading: 'Uploading document...',
      analyzing: 'Analyzing research field...',
      researching: 'Finding top scientists...',
      'finding-contacts': 'Searching for contact information...',
      complete: 'Analysis complete!'
    };
    return stages[stage] || '';
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold text-gray-800 mb-2">
            Research Paper Expert Finder
          </h1>
          <p className="text-gray-600">
            Upload a research paper to discover leading experts in the field
          </p>
        </div>

        {/* Upload Section */}
        <div className="bg-white rounded-lg shadow-lg p-8 mb-6">
          <div className="flex flex-col items-center">
            <div className="w-full max-w-md">
              <label className="flex flex-col items-center justify-center w-full h-48 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-indigo-500 hover:bg-indigo-50 transition-all">
                <div className="flex flex-col items-center justify-center pt-5 pb-6">
                  <Upload className="w-12 h-12 text-gray-400 mb-3" />
                  <p className="mb-2 text-sm text-gray-500">
                    <span className="font-semibold">Click to upload</span> or drag and drop
                  </p>
                  <p className="text-xs text-gray-500">PDF, TXT, or DOCX (MAX. 10MB)</p>
                </div>
                <input
                  type="file"
                  className="hidden"
                  onChange={handleFileChange}
                  accept=".pdf,.txt,.docx"
                />
              </label>

              {file && (
                <div className="mt-4 p-3 bg-indigo-50 rounded-lg flex items-center justify-between">
                  <div className="flex items-center">
                    <FileText className="w-5 h-5 text-indigo-600 mr-2" />
                    <span className="text-sm text-gray-700">{file.name}</span>
                  </div>
                  <button
                    onClick={() => setFile(null)}
                    className="text-red-500 hover:text-red-700 text-sm"
                  >
                    Remove
                  </button>
                </div>
              )}

              <button
                onClick={handleUpload}
                disabled={!file || loading}
                className="w-full mt-4 bg-indigo-600 text-white py-3 px-6 rounded-lg font-semibold hover:bg-indigo-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-all flex items-center justify-center"
              >
                {loading ? (
                  <>
                    <Loader2 className="w-5 h-5 mr-2 animate-spin" />
                    Processing...
                  </>
                ) : (
                  <>
                    <Users className="w-5 h-5 mr-2" />
                    Find Experts
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Loading Stage Indicator */}
          {loading && (
            <div className="mt-6 text-center">
              <div className="inline-flex items-center bg-blue-50 px-4 py-2 rounded-full">
                <Loader2 className="w-4 h-4 mr-2 animate-spin text-blue-600" />
                <span className="text-sm text-blue-700">{getStageMessage()}</span>
              </div>
            </div>
          )}

          {/* Error Message */}
          {error && (
            <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start">
              <AlertCircle className="w-5 h-5 text-red-500 mr-2 mt-0.5" />
              <div>
                <h3 className="text-sm font-semibold text-red-800">Error</h3>
                <p className="text-sm text-red-600">{error}</p>
              </div>
            </div>
          )}
        </div>

        {/* Results Section */}
        {results && (
          <div className="space-y-6">
            {/* Info Banner if no emails found */}
            {results.summary && results.summary.contacts_found === 0 && (
              <div className="bg-orange-50 border-l-4 border-orange-400 p-4 rounded-r-lg">
                <div className="flex items-start">
                  <AlertCircle className="w-5 h-5 text-orange-500 mr-3 mt-0.5 flex-shrink-0" />
                  <div>
                    <h3 className="text-sm font-semibold text-orange-800">Email Addresses Not Found</h3>
                    <p className="text-sm text-orange-700 mt-1">
                      The automated search couldn't find public email addresses for these scientists. 
                      This is common as many academics don't list emails publicly. 
                      Check the manual search tips below each scientist.
                    </p>
                  </div>
                </div>
              </div>
            )}
            
            {/* Field Detected */}
            <div className="bg-white rounded-lg shadow-lg p-6">
              <div className="flex items-center mb-4">
                <CheckCircle className="w-6 h-6 text-green-500 mr-2" />
                <h2 className="text-2xl font-bold text-gray-800">Research Field Detected</h2>
              </div>
              <div className="bg-gradient-to-r from-indigo-50 to-purple-50 p-4 rounded-lg mb-4">
                <p className="text-lg font-semibold text-indigo-900">{results.field}</p>
              </div>
              
              {/* Summary Stats */}
              {results.summary && (
                <div className="grid grid-cols-3 gap-3 mt-4">
                  <div className="text-center p-3 bg-blue-50 rounded-lg">
                    <p className="text-2xl font-bold text-blue-600">{results.summary.total_scientists}</p>
                    <p className="text-xs text-gray-600">Scientists Found</p>
                  </div>
                  <div className="text-center p-3 bg-green-50 rounded-lg">
                    <p className="text-2xl font-bold text-green-600">{results.summary.contacts_found}</p>
                    <p className="text-xs text-gray-600">Emails Found</p>
                  </div>
                  <div className="text-center p-3 bg-purple-50 rounded-lg">
                    <p className="text-2xl font-bold text-purple-600">{results.summary.homepages_found}</p>
                    <p className="text-xs text-gray-600">Homepages Found</p>
                  </div>
                </div>
              )}
            </div>

            {/* Scientists */}
            <div className="bg-white rounded-lg shadow-lg p-6">
              <h2 className="text-2xl font-bold text-gray-800 mb-6 flex items-center">
                <Users className="w-6 h-6 mr-2 text-indigo-600" />
                Top {results.scientists.length} Expert{results.scientists.length !== 1 ? 's' : ''} in the Field
              </h2>
              
              {results.scientists.length === 0 && (
                <div className="text-center py-8 bg-yellow-50 rounded-lg">
                  <AlertCircle className="w-12 h-12 text-yellow-600 mx-auto mb-3" />
                  <p className="text-gray-700">No experts found. The search tools may be temporarily unavailable.</p>
                  <p className="text-sm text-gray-500 mt-2">Try searching manually for "{results.field}" experts</p>
                </div>
              )}
              
              <div className="space-y-4">
                {results.scientists.map((scientist, index) => (
                  <div
                    key={index}
                    className="border border-gray-200 rounded-lg p-5 hover:shadow-md transition-shadow"
                  >
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <h3 className="text-xl font-semibold text-gray-800">
                          {index + 1}. {scientist.name}
                        </h3>
                        <p className="text-sm text-gray-500 mt-1">{scientist.field}</p>
                      </div>
                    </div>

                    <div className="mb-3">
                      <div className="flex items-start">
                        <Mail className={`w-4 h-4 mr-2 mt-1 flex-shrink-0 ${
                          scientist.contact_status === 'found' ? 'text-green-500' :
                          scientist.contact_status === 'homepage' ? 'text-blue-500' :
                          'text-orange-400'
                        }`} />
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <p className="text-sm font-semibold text-gray-700">Contact:</p>
                            {scientist.contact_status === 'found' && (
                              <span className="text-xs bg-green-100 text-green-700 px-2 py-0.5 rounded-full">
                                ✓ Found
                              </span>
                            )}
                            {scientist.contact_status === 'homepage' && (
                              <span className="text-xs bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full">
                                🌐 Homepage
                              </span>
                            )}
                            {scientist.contact_status === 'not_found' && (
                              <span className="text-xs bg-orange-100 text-orange-700 px-2 py-0.5 rounded-full">
                                ⚠ Not Found
                              </span>
                            )}
                          </div>
                          <p className={`text-sm ${
                            scientist.contact_status === 'found' ? 'text-green-700 font-mono' :
                            scientist.contact_status === 'homepage' ? 'text-blue-600' :
                            'text-orange-600 italic'
                          }`}>
                            {scientist.contact}
                          </p>
                          {scientist.contact_status === 'not_found' && (
                            <div className="mt-2 p-2 bg-blue-50 rounded border border-blue-200">
                              <p className="text-xs text-blue-700 font-semibold mb-1">
                                💡 Manual Search Tips:
                              </p>
                              <ul className="text-xs text-blue-600 space-y-0.5">
                                <li>• Search: "{scientist.name} university email"</li>
                                <li>• Check: Google Scholar profile</li>
                                <li>• Visit: University faculty directory</li>
                              </ul>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="bg-gray-50 p-4 rounded-lg">
                      <p className="text-sm font-semibold text-gray-700 mb-2">Suggested Message:</p>
                      <p className="text-sm text-gray-600 italic">{scientist.message}</p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}