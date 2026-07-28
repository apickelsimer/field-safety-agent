// Copyright 2026 Google LLC
// Licensed under the Apache License, Version 2.0 (the "License");

import { IconMessageChatbot, IconUser } from "@tabler/icons-react";

type AvatarProps = {
  avatarType: "user" | "bot";
  size?: "default" | "small";
};

const Avatar: React.FC<AvatarProps> = ({ avatarType, size = "default" }) => {
  const username = "Field Tech";

  const sizeVariants: { [key: string]: string } = {
    default: "h-10 w-10 leading-10 text-lg",
    small: "h-8 w-8 leading-8 text-sm",
  };

  const sizeClasses = sizeVariants[size] || sizeVariants.default;

  return (
    <div
      className={`${sizeClasses} flex flex-none select-none rounded-full
        ${
          avatarType && avatarType === "bot"
            ? "mr-2 bg-blue-600 dark:bg-blue-500"
            : "ml-2 bg-green-600 text-white dark:bg-green-500"
        }`}
    >
      {avatarType === "user" && (
        <span className="flex-1 text-center font-semibold">
          {username.charAt(0).toUpperCase()}
        </span>
      )}

      {avatarType === "bot" && (
        <IconMessageChatbot className="m-auto stroke-white" />
      )}

      {!avatarType && (
        <IconUser size={20} className="m-auto stroke-white" />
      )}
    </div>
  );
};

export default Avatar;
