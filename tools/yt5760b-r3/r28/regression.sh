set -eu
sed 's@\$R/next.bin@\$policy@g' ../r26/assertNext.sh > "$R/basechecks.sh"
policy="$R/r28.bin"
. "$R/basechecks.sh"
for version in r26 r28; do
 if [ "$version" = r26 ]; then policy=../r26/next.bin; want=deny; else policy=$R/r28.bin; want=allow; fi
 echo "$version"
 expect $want system_server_startup system_server_startup_tmpfs file execute
 expect $want init yt5760b_acc_exec file getattr
 expect $want mediacodec vndbinder_device chr_file read
done
expect allow system_server_startup dalvikcache_data_file file execute
for p in open read map execute; do expect allow init yt5760b_acc_exec file $p; done
expect allow init yt5760b_acc process transition
expect allow yt5760b_acc yt5760b_acc_exec file entrypoint
for p in open map ioctl getattr write; do expect allow mediacodec vndbinder_device chr_file $p; done
expect allow mediacodec vndservicemanager binder call
expect allow vndservicemanager mediacodec process getattr
expect deny untrusted_app vndbinder_device chr_file open
expect deny init yt5760b_acc_exec file execute_no_trans
expect deny shell kernel security setenforce

for t in thermal_service inputflinger_service; do
 expect allow system_server "$t" service_manager add
 expect allow system_server "$t" service_manager find
 expect deny untrusted_app "$t" service_manager add
 expect deny shell "$t" service_manager add
done
expect deny system_server default_android_service service_manager add
