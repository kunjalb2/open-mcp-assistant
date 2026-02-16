import { useState, useEffect } from 'react';
import { approvalsClient } from '../api/approvalsClient';

/**
 * ApprovalPopup component for Human-in-the-Loop (HITL) tool approval.
 *
 * This component displays a modal popup when the AI requests approval
 * to execute certain tools (like sending emails).
 *
 * @param {Object} props - Component props
 * @param {Array} props.approvals - Array of approval requests
 * @param {Function} props.onComplete - Callback when all approvals are processed
 */
export function ApprovalPopup({ approvals, onComplete }) {
  const [processing, setProcessing] = useState({});
  const [results, setResults] = useState({});

  // Clear results when approvals change
  useEffect(() => {
    setResults({});
  }, [approvals]);

  const handleApproval = async (requestId, approved) => {
    setProcessing((prev) => ({ ...prev, [requestId]: true }));

    try {
      const result = await approvalsClient.sendApproval({
        request_id: requestId,
        approved: approved,
      });

      setResults((prev) => ({ ...prev, [requestId]: approved ? 'approved' : 'denied' }));

      // Check if all approvals have been processed
      const allProcessed = approvals.every(
        (approval) => results[approval.request_id] || approval.request_id === requestId
      );

      if (allProcessed && typeof onComplete === 'function') {
        // Wait a moment to show the result before closing
        setTimeout(() => {
          onComplete();
        }, 1000);
      }
    } catch (error) {
      console.error('Failed to submit approval:', error);
      setResults((prev) => ({ ...prev, [requestId]: 'error' }));
    } finally {
      setProcessing((prev) => ({ ...prev, [requestId]: false }));
    }
  };

  // Don't render if no approvals
  if (!approvals || approvals.length === 0) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/50 backdrop-blur-sm animate-fade-in" />

      {/* Modal */}
      <div className="relative w-full max-w-2xl bg-white dark:bg-gray-800 rounded-2xl shadow-2xl animate-slide-up">
        {/* Header */}
        <div className="flex items-center gap-3 px-6 py-4 border-b border-gray-200 dark:border-gray-700">
          <div className="flex items-center justify-center w-10 h-10 bg-amber-100 dark:bg-amber-900/30 rounded-full">
            <svg className="w-6 h-6 text-amber-600 dark:text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
            </svg>
          </div>
          <div>
            <h2 className="text-lg font-semibold text-gray-900 dark:text-gray-100">
              Approval Required
            </h2>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              The AI wants to perform the following action(s)
            </p>
          </div>
        </div>

        {/* Content */}
        <div className="px-6 py-4 max-h-[60vh] overflow-y-auto space-y-3">
          {approvals.map((approval, index) => {
            const result = results[approval.request_id];
            const isProcessing = processing[approval.request_id];

            return (
              <div
                key={approval.request_id}
                className={`p-4 rounded-xl border-2 transition-all ${
                  result === 'approved'
                    ? 'border-green-500 bg-green-50 dark:bg-green-900/20'
                    : result === 'denied'
                    ? 'border-red-500 bg-red-50 dark:bg-red-900/20'
                    : result === 'error'
                    ? 'border-orange-500 bg-orange-50 dark:bg-orange-900/20'
                    : 'border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50'
                }`}
              >
                {/* Index badge */}
                <div className="flex items-start gap-3">
                  <span className="flex-shrink-0 w-6 h-6 flex items-center justify-center bg-purple-100 dark:bg-purple-900/30 rounded-full text-xs font-semibold text-purple-600 dark:text-purple-400">
                    {index + 1}
                  </span>

                  <div className="flex-1 min-w-0">
                    {/* Tool description */}
                    <h3 className="font-semibold text-gray-900 dark:text-gray-100 mb-2">
                      {approval.tool_description}
                    </h3>

                    {/* Arguments */}
                    <div className="mb-3">
                      <p className="text-xs text-gray-500 dark:text-gray-400 mb-1">Arguments:</p>
                      <pre className="text-xs bg-gray-100 dark:bg-gray-800 p-3 rounded-lg overflow-x-auto">
                        <code>{JSON.stringify(approval.arguments, null, 2)}</code>
                      </pre>
                    </div>

                    {/* Request ID */}
                    <p className="text-xs text-gray-400 dark:text-gray-500">
                      ID: <code className="px-1 py-0.5 bg-gray-200 dark:bg-gray-700 rounded">{approval.request_id}</code>
                    </p>
                  </div>

                  {/* Action buttons */}
                  <div className="flex-shrink-0 flex items-center gap-2">
                    {result === 'approved' ? (
                      <span className="flex items-center gap-1.5 px-3 py-1.5 bg-green-500 text-white rounded-lg text-sm font-medium">
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                        </svg>
                        Approved
                      </span>
                    ) : result === 'denied' ? (
                      <span className="flex items-center gap-1.5 px-3 py-1.5 bg-red-500 text-white rounded-lg text-sm font-medium">
                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                        Denied
                      </span>
                    ) : result === 'error' ? (
                      <span className="flex items-center gap-1.5 px-3 py-1.5 bg-orange-500 text-white rounded-lg text-sm font-medium">
                        Error
                      </span>
                    ) : (
                      <>
                        <button
                          onClick={() => handleApproval(approval.request_id, true)}
                          disabled={isProcessing}
                          className="px-3 py-1.5 bg-green-500 hover:bg-green-600 disabled:bg-green-400 text-white rounded-lg text-sm font-medium transition-colors disabled:cursor-not-allowed flex items-center gap-1"
                        >
                          {isProcessing ? (
                            <>
                              <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                              </svg>
                              Processing
                            </>
                          ) : (
                            <>
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                              </svg>
                              Approve
                            </>
                          )}
                        </button>
                        <button
                          onClick={() => handleApproval(approval.request_id, false)}
                          disabled={isProcessing}
                          className="px-3 py-1.5 bg-red-500 hover:bg-red-600 disabled:bg-red-400 text-white rounded-lg text-sm font-medium transition-colors disabled:cursor-not-allowed flex items-center gap-1"
                        >
                          {isProcessing ? (
                            <>
                              <svg className="animate-spin w-4 h-4" fill="none" viewBox="0 0 24 24">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                              </svg>
                              Processing
                            </>
                          ) : (
                            <>
                              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                              </svg>
                              Deny
                            </>
                          )}
                        </button>
                      </>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Footer */}
        <div className="px-6 py-4 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900/50 rounded-b-2xl">
          <p className="text-sm text-gray-500 dark:text-gray-400">
            ⏰ Requests expire in 5 minutes
          </p>
        </div>
      </div>
    </div>
  );
}
