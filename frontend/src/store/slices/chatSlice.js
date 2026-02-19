import { createSlice } from '@reduxjs/toolkit';

const loadState = () => {
  try {
    const serializedState = localStorage.getItem('chatMessages');
    if (serializedState === null) {
      return { messages: [] };
    }
    return { messages: JSON.parse(serializedState) };
  } catch (err) {
    return { messages: [] };
  }
};

const saveMessages = (messages) => {
  try {
    const serializedState = JSON.stringify(messages);
    localStorage.setItem('chatMessages', serializedState);
  } catch (err) {
    // Ignore write errors
  }
};

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    messages: loadState().messages,
    isStreaming: false,
    currentStreamingContent: '',
    error: null,
  },
  reducers: {
    addMessage: (state, action) => {
      state.messages.push(action.payload);
      saveMessages(state.messages);
    },
    setMessages: (state, action) => {
      state.messages = action.payload;
      saveMessages(state.messages);
    },
    clearMessages: (state) => {
      state.messages = [];
      localStorage.removeItem('chatMessages');
    },
    setStreaming: (state, action) => {
      state.isStreaming = action.payload;
    },
    setCurrentStreamingContent: (state, action) => {
      state.currentStreamingContent = action.payload;
    },
    appendStreamingContent: (state, action) => {
      state.currentStreamingContent += action.payload;
    },
    completeStreaming: (state) => {
      if (state.currentStreamingContent) {
        state.messages.push({
          role: 'assistant',
          content: state.currentStreamingContent,
        });
        saveMessages(state.messages);
      }
      state.isStreaming = false;
      state.currentStreamingContent = '';
    },
    setError: (state, action) => {
      state.error = action.payload;
    },
    clearError: (state) => {
      state.error = null;
    },
  },
});

export const {
  addMessage,
  setMessages,
  clearMessages,
  setStreaming,
  setCurrentStreamingContent,
  appendStreamingContent,
  completeStreaming,
  setError,
  clearError: clearChatError,
} = chatSlice.actions;

export default chatSlice.reducer;

// Selectors
export const selectMessages = (state) => state.chat.messages;
export const selectIsStreaming = (state) => state.chat.isStreaming;
export const selectCurrentStreamingContent = (state) => state.chat.currentStreamingContent;
export const selectChatError = (state) => state.chat.error;
