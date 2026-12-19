set -eu
b=out/host/linux-x86/bin/sepolicy-analyze
expect(){
 if "$b" "$R/next.bin" neverallow -n "neverallow $2 $3:$4 $5;" > "$R/avtest" 2>&1; then res=deny; else grep -q 'neverallow violated by allow' "$R/avtest" || { cat "$R/avtest"; exit 1; }; res=allow; fi
 echo "$res $2 $3:$4 $5 (expected $1)"
}
for x in init vendor_init ueventd apexd; do expect allow $x system_bootstrap_lib_file file execute; done
for x in bootanim system_app platform_app untrusted_app untrusted_app_27 merged_hal_service system_server priv_app mediacodec surfaceflinger hal_graphics_composer_default; do expect allow $x proc_ged file ioctl; done
expect allow netd network_stack binder call
expect allow apexd vold_service service_manager find
expect deny yt5760b_acc selinuxfs file read
expect allow yt5760b_acc yt26_mcu_device chr_file write
expect allow vendor_init agpsd_data_file dir setattr
for x in mnld mtk_agpsd; do expect allow $x agpsd_data_file sock_file write; expect allow $x agpsd_data_file dir add_name; done
expect deny untrusted_app vendor_default_prop file read
expect deny untrusted_app selinuxfs file write
expect deny untrusted_app system_bootstrap_lib_file file execute
expect deny untrusted_app block_device blk_file write
expect deny shell kernel security setenforce
expect deny yt5760b_acc selinuxfs file write
expect deny untrusted_app proc_ged file execute
expect deny untrusted_app kernel security setenforce
for t in yt5760b_acc yt26_media; do
 for v in 'system_file file read' 'system_lib_file file execute' 'system_linker_exec file execute' 'exported3_system_prop file read' 'logdw_socket sock_file write' 'logd unix_dgram_socket sendto' 'binder_device chr_file ioctl' 'zygote_exec file execute' 'device dir search' 'null_device chr_file write' 'self process fork'; do expect allow "$t" ${v/self/$t}; done
done
expect allow yt5760b_acc mygpio_device chr_file ioctl
expect allow yt5760b_acc yt26_mcu_device chr_file ioctl
expect allow yt5760b_acc activity_service service_manager find
expect allow yt5760b_acc input_device chr_file ioctl
expect allow yt5760b_acc sysfs_wakeup_reasons file read
expect allow yt26_media adau1701_i2c_device chr_file write
expect allow yt26_media audio_service service_manager find
expect allow init yt26_media process transition
expect deny yt26_media yt26_mcu_device chr_file write
expect deny yt26_media kernel security setenforce
expect deny yt5760b_acc kernel security setenforce
expect deny untrusted_app yt26_mcu_device chr_file write
expect deny untrusted_app adau1701_i2c_device chr_file write
expect deny shell adau1701_i2c_device chr_file write
expect deny yt5760b_acc ttyS_device chr_file write
expect deny yt26_media system_data_file file write
expect deny yt5760b_acc system_data_file file write
expect allow ueventd yt26_mcu_device chr_file create
expect allow yt5760b_acc yt26_mcu_device chr_file open
expect allow yt5760b_acc yt26_mcu_device chr_file read
expect allow yt26_media adau1701_i2c_device chr_file open
expect allow yt26_media adau1701_i2c_device chr_file ioctl
expect allow yt5760b_acc mygpio_device chr_file open
expect deny yt5760b_acc adau1701_i2c_device chr_file write
expect deny yt26_media input_device chr_file read
expect deny yt26_media selinuxfs file write
