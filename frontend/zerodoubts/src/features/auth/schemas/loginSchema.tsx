import {z} from 'zod';

export const loginSchema = z.object({
    email:z
            .string()
            .trim()
            .min(2, "E-mail deve ter no mínimo 2 caracteres.")
            .max(254, "E-mail deve ter no máximo 254 caracteres."),
    
    password:z
        .string()
        .trim()
        .min(8, "Senha deve ter no mínimo 8 caracteres.")
        .max(100, "Senha deve ter no máximo 100 caracteres.")
});

export default loginSchema