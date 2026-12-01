#include "zink_format.h"
#include "vk_format.h"

int
main(int argc, char *argv[])
{
   int ret = 0;
   for (int i = 0; i < PIPE_FORMAT_COUNT; ++i) {
      enum pipe_format pipe_fmt = i;
      VkFormat vk_fmt = vk_format_from_pipe_format(i);

      /* skip unsupported formats */
      if (vk_fmt == VK_FORMAT_UNDEFINED)
         continue;

      enum pipe_format roundtrip = vk_format_to_pipe_format(vk_fmt);

      /* Vulkan has one format for each of these Gallium alias pairs. Check
       * the canonical format instead of requiring a one-to-one mapping.
       */
      enum pipe_format expected = pipe_fmt;
      switch (pipe_fmt) {
      case PIPE_FORMAT_ETC1_RGB8:
         expected = PIPE_FORMAT_ETC2_RGB8;
         break;
      case PIPE_FORMAT_U8Y8V8Y8_422_UNORM:
         expected = PIPE_FORMAT_B8G8_R8G8_422_UNORM;
         break;
      case PIPE_FORMAT_Y8U8Y8V8_422_UNORM:
         expected = PIPE_FORMAT_G8B8_G8R8_422_UNORM;
         break;
      case PIPE_FORMAT_Y8_U8V8_420_UNORM:
         expected = PIPE_FORMAT_G8_B8R8_420_UNORM;
         break;
      default:
         break;
      }

      if (roundtrip != expected) {
         fprintf(stderr, "Format does not roundtrip\n"
                         "\tgot: %s\n"
                         "\texpected: %s\n",
                         util_format_name(roundtrip),
                         util_format_name(expected));
         ret = 1;
      }
   }
   return ret;
}
