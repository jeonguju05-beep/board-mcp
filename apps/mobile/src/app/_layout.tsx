import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';

import { ApiError } from '../api';
import { color } from '../ui';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { staleTime: 30_000, retry: (n, e) => n < 1 && !(e instanceof ApiError && e.status >= 400 && e.status < 500) },
  },
});

export default function Layout() {
  return (
    <QueryClientProvider client={queryClient}>
      <StatusBar style="dark" />
      <Stack screenOptions={{ contentStyle: { backgroundColor: color.bg }, headerTintColor: color.fg, headerShadowVisible: false }}>
        <Stack.Screen name="index" options={{ title: '서비스 쇼케이스' }} />
        <Stack.Screen name="posts/[id]" options={{ title: '' }} />
        <Stack.Screen name="editor" options={{ title: '서비스 등록' }} />
        <Stack.Screen name="login" options={{ title: '관리자 로그인' }} />
      </Stack>
    </QueryClientProvider>
  );
}
