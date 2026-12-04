import {z} from 'zod';

export const registerSchema = z.object({
    name:z
        .string()
        .trim()
        .min(2, "Nome deve ter no mínimo 2 caracteres.")
        .max(80, "Nome deve ter no máximo 80 caracteres."),
    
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

export default registerSchema;