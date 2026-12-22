import { useQuery } from '@tanstack/react-query';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, View, type TextInputProps } from 'react-native';

import { restoreSession } from './api';

export const color = {
  fg: '#1f2328', muted: '#6b7280', line: '#e5e7eb', bg: '#f7f7f8', card: '#fff',
  accent: '#2563eb', accentSoft: '#eff4ff', danger: '#dc2626',
};

export const useAdmin = () => useQuery({ queryKey: ['me'], queryFn: restoreSession }).data ?? false;

type ButtonProps = { label: string; onPress: () => void; kind?: 'primary' | 'plain' | 'danger'; disabled?: boolean };

export function Button({ label, onPress, kind = 'plain', disabled }: ButtonProps) {
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [s.btn, kind === 'primary' && s.btnPrimary, (pressed || disabled) && { opacity: 0.6 }]}
    >
      <Text style={[s.btnText, kind === 'primary' && { color: '#fff' }, kind === 'danger' && { color: color.danger }]}>{label}</Text>
    </Pressable>
  );
}

export function Tag({ label, count, on, onPress }: { label: string; count?: number; on?: boolean; onPress?: () => void }) {
  return (
    <Pressable accessibilityRole="button" accessibilityState={{ selected: on }} onPress={onPress} hitSlop={6} style={[s.tag, on && { backgroundColor: color.accent }]}>
      <Text style={[s.tagText, on && { color: '#fff' }]}>{label}{count === undefined ? '' : `  ${count}`}</Text>
    </Pressable>
  );
}

export function Field({ label, error, hint, style, ...input }: TextInputProps & { label: string; error?: string; hint?: string }) {
  return (
    <View style={{ gap: 4 }}>
      <Text style={s.label}>{label}</Text>
      <TextInput accessibilityLabel={label} placeholderTextColor="#9ca3af" {...input} style={[s.input, !!error && { borderColor: color.danger }, style]} />
      {error ? <Text style={s.error}>{error}</Text> : hint ? <Text style={s.muted}>{hint}</Text> : null}
    </View>
  );
}

export const Loading = () => <ActivityIndicator style={{ padding: 32 }} color={color.accent} accessibilityLabel="불러오는 중" />;

export function Failed({ message, retry }: { message: string; retry?: () => void }) {
  return (
    <View style={{ padding: 32, gap: 12, alignItems: 'center' }}>
      <Text style={s.muted}>{message}</Text>
      {retry && <Button label="다시 시도" onPress={retry} />}
    </View>
  );
}

export const s = StyleSheet.create({
  btn: { minHeight: 44, paddingHorizontal: 16, borderRadius: 8, borderWidth: 1, borderColor: color.line, backgroundColor: color.card, alignItems: 'center', justifyContent: 'center' },
  btnPrimary: { backgroundColor: color.accent, borderColor: color.accent },
  btnText: { fontSize: 15, fontWeight: '600', color: color.fg },
  tag: { paddingHorizontal: 11, paddingVertical: 5, borderRadius: 99, backgroundColor: color.accentSoft },
  tagText: { fontSize: 13, color: color.accent },
  input: { minHeight: 46, paddingHorizontal: 12, paddingVertical: 10, borderRadius: 8, borderWidth: 1, borderColor: color.line, backgroundColor: color.card, fontSize: 16, color: color.fg },
  label: { fontSize: 14, fontWeight: '600', color: color.fg },
  muted: { fontSize: 13, color: color.muted },
  error: { fontSize: 13, color: color.danger },
  card: { backgroundColor: color.card, borderRadius: 12, borderWidth: 1, borderColor: color.line, padding: 16, gap: 10 },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  h1: { fontSize: 24, fontWeight: '700', color: color.fg },
  h2: { fontSize: 17, fontWeight: '700', color: color.fg },
  body: { fontSize: 15, lineHeight: 23, color: color.fg },
});
