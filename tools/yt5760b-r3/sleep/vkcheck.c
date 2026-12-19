#include <stdio.h>
#include <stdlib.h>
#include <vulkan/vulkan.h>
#define OK(call)                        \
  do {                                  \
    VkResult r = (call);                \
    if (r != VK_SUCCESS) {              \
      printf("FAIL %s %d\n", #call, r); \
      return 1;                         \
    }                                   \
  } while (0)
VkPhysicalDeviceMemoryProperties mem;
unsigned type(unsigned mask, unsigned flags) {
  for (unsigned i = 0; i < mem.memoryTypeCount; i++)
    if ((mask & (1u << i)) &&
        (mem.memoryTypes[i].propertyFlags & flags) == flags)
      return i;
  puts("no memory type");
  exit(2);
}
int main() {
  setbuf(stdout, NULL);
  VkInstance inst;
  VkApplicationInfo app = {.sType = VK_STRUCTURE_TYPE_APPLICATION_INFO,
                           .pApplicationName = "YT GPU check",
                           .apiVersion = VK_API_VERSION_1_0};
  VkInstanceCreateInfo ci = {.sType = VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO,
                             .pApplicationInfo = &app};
  OK(vkCreateInstance(&ci, NULL, &inst));
  uint32_t n = 1;
  VkPhysicalDevice gpu;
  OK(vkEnumeratePhysicalDevices(inst, &n, &gpu));
  if (!n) {
    puts("No GPU");
    return 2;
  }
  VkPhysicalDeviceProperties p;
  vkGetPhysicalDeviceProperties(gpu, &p);
  printf("%s vendor=%x API %u.%u.%u driver=%x\n", p.deviceName, p.vendorID,
         VK_VERSION_MAJOR(p.apiVersion), VK_VERSION_MINOR(p.apiVersion),
         VK_VERSION_PATCH(p.apiVersion), p.driverVersion);
  vkGetPhysicalDeviceMemoryProperties(gpu, &mem);
  VkQueueFamilyProperties q[32];
  n = 32;
  vkGetPhysicalDeviceQueueFamilyProperties(gpu, &n, q);
  unsigned i = 0;
  while (i < n && !(q[i].queueFlags & VK_QUEUE_GRAPHICS_BIT)) i++;
  if (i == n) return 3;
  float priority = 1;
  VkDeviceQueueCreateInfo qc = {
      .sType = VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO,
      .queueFamilyIndex = i,
      .queueCount = 1,
      .pQueuePriorities = &priority};
  VkDeviceCreateInfo dc = {.sType = VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO,
                           .queueCreateInfoCount = 1,
                           .pQueueCreateInfos = &qc};
  VkDevice dev;
  OK(vkCreateDevice(gpu, &dc, NULL, &dev));
  VkQueue queue;
  vkGetDeviceQueue(dev, i, 0, &queue);
  VkImageCreateInfo ic = {.sType = VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO,
                          .imageType = VK_IMAGE_TYPE_2D,
                          .format = VK_FORMAT_R8G8B8A8_UNORM,
                          .extent = {64, 64, 1},
                          .mipLevels = 1,
                          .arrayLayers = 1,
                          .samples = VK_SAMPLE_COUNT_1_BIT,
                          .usage = VK_IMAGE_USAGE_TRANSFER_DST_BIT |
                                   VK_IMAGE_USAGE_TRANSFER_SRC_BIT};
  VkImage im;
  OK(vkCreateImage(dev, &ic, NULL, &im));
  VkMemoryRequirements mr;
  vkGetImageMemoryRequirements(dev, im, &mr);
  VkMemoryAllocateInfo ma = {.sType = VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO,
                             .allocationSize = mr.size,
                             .memoryTypeIndex = type(mr.memoryTypeBits, 0)};
  VkDeviceMemory mi, mb;
  OK(vkAllocateMemory(dev, &ma, NULL, &mi));
  OK(vkBindImageMemory(dev, im, mi, 0));
  VkBufferCreateInfo bc = {.sType = VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO,
                           .size = 16384,
                           .usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT};
  VkBuffer buf;
  OK(vkCreateBuffer(dev, &bc, NULL, &buf));
  vkGetBufferMemoryRequirements(dev, buf, &mr);
  ma.allocationSize = mr.size;
  ma.memoryTypeIndex =
      type(mr.memoryTypeBits, VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT |
                                  VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);
  OK(vkAllocateMemory(dev, &ma, NULL, &mb));
  OK(vkBindBufferMemory(dev, buf, mb, 0));
  VkCommandPoolCreateInfo pc = {
      .sType = VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO,
      .queueFamilyIndex = i};
  VkCommandPool pool;
  OK(vkCreateCommandPool(dev, &pc, NULL, &pool));
  VkCommandBufferAllocateInfo ca = {
      .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO,
      .commandPool = pool,
      .commandBufferCount = 1};
  VkCommandBuffer cmd;
  OK(vkAllocateCommandBuffers(dev, &ca, &cmd));
  VkCommandBufferBeginInfo begin = {
      .sType = VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};
  OK(vkBeginCommandBuffer(cmd, &begin));
  VkImageMemoryBarrier bar = {
      .sType = VK_STRUCTURE_TYPE_IMAGE_MEMORY_BARRIER,
      .image = im,
      .subresourceRange = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1},
      .srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
      .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED,
      .newLayout = VK_IMAGE_LAYOUT_TRANSFER_DST_OPTIMAL,
      .dstAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT};
  vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TOP_OF_PIPE_BIT,
                       VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, NULL, 0, NULL, 1,
                       &bar);
  VkClearColorValue color = {.float32 = {1, 0, 1, 1}};
  vkCmdClearColorImage(cmd, im, bar.newLayout, &color, 1,
                       &bar.subresourceRange);
  bar.oldLayout = bar.newLayout;
  bar.newLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL;
  bar.srcAccessMask = bar.dstAccessMask;
  bar.dstAccessMask = VK_ACCESS_TRANSFER_READ_BIT;
  vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT,
                       VK_PIPELINE_STAGE_TRANSFER_BIT, 0, 0, NULL, 0, NULL, 1,
                       &bar);
  VkBufferImageCopy copy = {
      .imageSubresource = {VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1},
      .imageExtent = {64, 64, 1}};
  vkCmdCopyImageToBuffer(cmd, im, bar.newLayout, buf, 1, &copy);
  VkMemoryBarrier host = {.sType = VK_STRUCTURE_TYPE_MEMORY_BARRIER,
                          .srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT,
                          .dstAccessMask = VK_ACCESS_HOST_READ_BIT};
  vkCmdPipelineBarrier(cmd, VK_PIPELINE_STAGE_TRANSFER_BIT,
                       VK_PIPELINE_STAGE_HOST_BIT, 0, 1, &host, 0, NULL, 0,
                       NULL);
  OK(vkEndCommandBuffer(cmd));
  VkSubmitInfo submit = {.sType = VK_STRUCTURE_TYPE_SUBMIT_INFO,
                         .commandBufferCount = 1,
                         .pCommandBuffers = &cmd};
  OK(vkQueueSubmit(queue, 1, &submit, VK_NULL_HANDLE));
  OK(vkQueueWaitIdle(queue));
  void *data;
  OK(vkMapMemory(dev, mb, 0, 16384, 0, &data));
  unsigned matched = 0;
  for (int j = 0; j < 4096; j++) matched += ((uint32_t *)data)[j] == 0xffff00ff;
  printf("verified %u/4096 pixels\n", matched);
  vkUnmapMemory(dev, mb);
  vkDestroyCommandPool(dev, pool, NULL);
  vkDestroyBuffer(dev, buf, NULL);
  vkDestroyImage(dev, im, NULL);
  vkFreeMemory(dev, mi, NULL);
  vkFreeMemory(dev, mb, NULL);
  vkDestroyDevice(dev, NULL);
  vkDestroyInstance(inst, NULL);
  return matched == 4096 ? 0 : 4;
}
